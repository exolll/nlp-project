"""Render an ablation and error-analysis report from a scored live run."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median


def read_rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def pct(value):
    return 'n/a' if value is None else f'{value * 100:.1f}%'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results', type=Path, required=True)
    parser.add_argument('--gold', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    results = args.results
    summary = json.loads((results / 'summary.json').read_text(encoding='utf-8'))
    scores = read_rows(results / 'scores.jsonl')
    recommendations = read_rows(results / 'recommendations.jsonl')
    traces = read_rows(results / 'traces.jsonl')
    judgments = {row['question_id'] + row['version']: row for row in read_rows(results / 'judgments.jsonl')}
    run_meta = json.loads((results / 'run.json').read_text(encoding='utf-8')) if (results / 'run.json').exists() else {}
    gold = {row['question_id']: row for row in read_rows(args.gold)}
    trace_key = {(row['run_id'], row['version'], row['question_id']): row for row in traces}
    rec_key = {(row['run_id'], row['version'], row['question_id']): row for row in recommendations}
    meta_row = next((row for row in recommendations if row.get('status') == 'ok' and row.get('embedding_model')),
                    next((row for row in recommendations if row.get('status') == 'ok'), recommendations[0] if recommendations else {}))
    versions = [version for version in ('B0', 'B1', 'B2', 'B3', 'B4') if version in summary]
    lines = [
        '# D10 B0–B4 消融结果', '',
        f'- 结果目录：`{results}`',
        f'- 语料清单 SHA-256：`{meta_row.get("corpus_sha256", "n/a")}`',
        f'- Prompt：`{meta_row.get("prompt_version", "n/a")}`',
        f'- 模型：`{meta_row.get("chat_model", "n/a")}` / `{meta_row.get("embedding_model", "n/a")}`',
        f'- Top-k：{run_meta.get("first_pass_top_k", "n/a")}；补检上限：{run_meta.get("repair_limit", "n/a")} 次',
        '', '## 1. 汇总', '',
        '| 版本 | 成功/总 | Top-1 | 通过率 | 引用正确率 | Groundedness | 缺失引用 | 中位延迟 (ms) | 平均生成调用 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for version in versions:
        row = summary[version]
        version_traces = [trace for key, trace in trace_key.items() if key[1] == version and trace.get('status') == 'ok']
        calls = [trace.get('generation_calls', 0) for trace in version_traces]
        lines.append(
            f"| {version} | {row['successful_runs']} | {pct(row.get('top1'))} | {pct(row.get('pass_rate'))} | "
            f"{pct(row.get('citation_accuracy'))} | {pct(row.get('groundedness'))} | "
            f"{row.get('missing_citations', 'n/a')} | {row.get('median_latency_ms', 0):.0f} | "
            f"{sum(calls) / len(calls):.2f} |" if calls else
            f"| {version} | {row['successful_runs']} | {pct(row.get('top1'))} | {pct(row.get('pass_rate'))} | "
            f"{pct(row.get('citation_accuracy'))} | {pct(row.get('groundedness'))} | "
            f"{row.get('missing_citations', 'n/a')} | {row.get('median_latency_ms', 0):.0f} | n/a |")
    lines += ['', '## 2. 逐题结果（通过 = P，未通过 = F，空 = 未判/失败）', '',
              '| 题号 | 类型 | 可接受仓库 | ' + ' | '.join(versions) + ' |',
              '|---|---|---|' + '|'.join(['---:'] * len(versions)) + '|']
    for qid, gold_row in gold.items():
        cells = []
        for version in versions:
            mark = judgments.get(qid + version)
            cells.append('' if mark is None else ('P' if mark['passed'] else 'F'))
        kind = gold_row.get('kind', '')
        acceptable = ', '.join(gold_row.get('acceptable_repositories', [])) or '（弃权）'
        lines.append(f"| {qid} | {kind} | {acceptable} | " + ' | '.join(cells) + ' |')
    lines += ['', '## 3. 错误分类', '']
    errors = Counter()
    examples = defaultdict(list)
    for score in scores:
        qid, version = score['question_id'], score['version']
        if score.get('passed') is not False:
            continue
        gold_row = gold[qid]
        recs = rec_key.get((score['run_id'], version, qid), {})
        recommendations = recs.get('recommendations', [])
        if not gold_row.get('acceptable_repositories'):
            if recommendations:
                errors['弃权题误推荐'] += 1
                examples['弃权题误推荐'].append(f"{qid} {version}: {recommendations[0]['repository']}")
            else:
                errors['弃权题未明确弃权'] += 1
                examples['弃权题未明确弃权'].append(f"{qid} {version}: {recs.get('conclusion') or '(empty conclusion)'}")
        elif not recommendations:
            errors['空推荐'] += 1
            examples['空推荐'].append(f"{qid} {version}")
        elif recommendations[0]['repository'] not in gold_row['acceptable_repositories']:
            errors['Top-1 错误'] += 1
            examples['Top-1 错误'].append(f"{qid} {version}: {recommendations[0]['repository']}")
        elif not recommendations[0].get('hard_conditions_met'):
            errors['Top-1 正确但必需项未全部支持'] += 1
            examples['Top-1 正确但必需项未全部支持'].append(f"{qid} {version}: {recommendations[0]['repository']}")
        else:
            errors['其他'] += 1
    lines += ['| 错误类型 | 次数 | 示例 |', '|---|---:|---|']
    for name, count in errors.most_common():
        lines.append(f"| {name} | {count} | {'；'.join(examples[name][:3])} |")
    lines += ['', '## 4. 补检与引用', '']
    for version in versions:
        version_traces = [trace for key, trace in trace_key.items() if key[1] == version and trace.get('status') == 'ok']
        repairs = [trace.get('repair', {}) for trace in version_traces]
        completed = sum(repair.get('status') == 'completed' for repair in repairs)
        attempts = sum(len(repair.get('attempts', [])) for repair in repairs)
        new_evidence = sum(len(attempt.get('new_evidence', [])) for repair in repairs for attempt in repair.get('attempts', []))
        lines.append(f"- {version}: 补检完成 {completed}/{len(repairs)}，尝试 {attempts} 次，新增证据 {new_evidence} 块")
    lines += ['', '## 5. 限制', '',
              '- 引用支持判定是“引用块行号是否覆盖该仓库的冻结证据 span”的确定性一版；它比格式检查严格，但仍可能把包含证据的宽块判为支持，需人工抽样纠偏。',
              '- 通过要求 Top-1 是可接受仓库且该仓库所有必需项都有有效引用；这会惩罚“推荐对了但只支持一部分”的结果。',
              '- 每格单次运行，temperature=0、seed=42；服务端不保证逐字确定性，仍存在生成波动。',
              '- 闭世界：只在 23 个冻结仓库内推荐；语料外更合适的项目不计入金标准。',
              '- 延迟包含共享向量索引构建后的单题生成与校验，不含索引构建；并发/代理状态会影响延迟。',
              '', '## 6. 原始文件', '',
              f'- `{(results / "recommendations.jsonl").as_posix()}`',
              f'- `{(results / "traces.jsonl").as_posix()}`',
              f'- `{(results / "scores.jsonl").as_posix()}`',
              f'- `{(results / "summary.json").as_posix()}`',
              f'- `{(results / "judgments.jsonl").as_posix()}`',
              f'- `{(results / "citation_audit.jsonl").as_posix()}`']
    args.out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'wrote {args.out}')


if __name__ == '__main__':
    main()