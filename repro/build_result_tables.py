"""Rebuild the two D10 result tables from run logs (read-only)."""
import argparse
import csv
import json
import statistics
from pathlib import Path

PEAK = {'cache': 0.30, 'input': 3.00, 'output': 9.00}  # CNY per 1M tokens


def read_rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def judge_metrics(judged_dir, version=None):
    rows = read_rows(Path(judged_dir) / 'judgments.jsonl')
    if version:
        rows = [row for row in rows if row['version'] == version]
    positives = [row for row in rows if row['top1'] is not None]
    pairs = sum(row['citation_pairs'] for row in rows)
    support = sum(row['supporting_pairs'] for row in rows)
    claims = sum(row['checkable_claims'] for row in rows)
    supported = sum(row['supported_claims'] for row in rows)
    return {
        'judged_runs': len(rows),
        'passed': sum(bool(row['passed']) for row in rows),
        'pass_rate': sum(bool(row['passed']) for row in rows) / len(rows) if rows else None,
        'positive_runs': len(positives),
        'top1_count': sum(bool(row['top1']) for row in positives),
        'top1': sum(bool(row['top1']) for row in positives) / len(positives) if positives else None,
        'citation_pairs': pairs,
        'supporting_pairs': support,
        'citation_accuracy': support / pairs if pairs else None,
        'checkable_claims': claims,
        'supported_claims': supported,
        'groundedness': supported / claims if claims else None,
        'missing_citations': sum(row['missing_citations'] for row in rows),
        'median_latency_ms': statistics.median(row['elapsed_ms'] for row in rows if row['elapsed_ms'] is not None)
        if rows else None,
    }


def usage_cost(rows):
    prompt = completion = hit = miss = 0
    for row in rows:
        if row.get('kind') != 'chat':
            continue
        p = int(row.get('prompt_tokens') or 0)
        c = int(row.get('completion_tokens') or 0)
        h = int(row.get('prompt_cache_hit_tokens') or
                (row.get('prompt_tokens_details') or {}).get('cached_tokens') or 0)
        m = row.get('prompt_cache_miss_tokens')
        m = int(m) if m is not None else max(p - h, 0)
        prompt += p
        completion += c
        hit += h
        miss += m
    peak = (hit * PEAK['cache'] + miss * PEAK['input'] + completion * PEAK['output']) / 1_000_000
    return {'prompt_tokens': prompt, 'completion_tokens': completion,
            'cache_hit_tokens': hit, 'cache_miss_tokens': miss,
            'peak_cost_cny': peak, 'valley_cost_cny': peak / 2}


def expected_calls(traces):
    """Expected chat/embed usage rows per run, in trace write order."""
    plan = []
    for trace in traces:
        version = trace['version']
        if trace.get('status') != 'ok':
            raise ValueError(f"failed trace {version} {trace['question_id']}: usage replay unsupported")
        if version in ('B0', 'B1', 'B2', 'B3', 'B4'):
            chat = int(trace['generation_calls'])
            embed = 0
            if version in ('B2', 'B3', 'B4'):
                embed = 1
                if version == 'B4':
                    attempts = (trace.get('repair') or {}).get('attempts') or []
                    embed += sum(1 for attempt in attempts if attempt.get('new_evidence'))
        elif version == 'B1x3':
            chat = int(trace['generation_calls'])
            embed = 0
        else:
            raise ValueError(f'unknown version {version}')
        plan.append((trace['version'], trace['question_id'], chat, embed))
    return plan


def attribute_usage(usage, expected):
    per_version = {}
    cursor = 0
    while cursor < len(usage) and usage[cursor].get('kind') == 'embed':
        cursor += 1  # dense index build, outside per-question runs
    for version, qid, chat_n, embed_n in expected:
        chat = embed = 0
        while (chat < chat_n or embed < embed_n) and cursor < len(usage):
            row = usage[cursor]
            if row.get('kind') == 'chat' and chat < chat_n:
                chat += 1
            elif row.get('kind') == 'embed' and embed < embed_n:
                embed += 1
            else:
                raise ValueError(f'usage order mismatch at row {cursor} for {version} {qid}')
            per_version.setdefault(version, []).append(row)
            cursor += 1
        if chat != chat_n or embed != embed_n:
            raise ValueError(f'usage short for {version} {qid}: {chat}/{chat_n} chat, {embed}/{embed_n} embed')
    if cursor != len(usage):
        raise ValueError(f'unconsumed usage rows: {len(usage) - cursor}')
    return per_version


def run_table_seed42(run_dir):
    run_dir = Path(run_dir)
    traces = read_rows(run_dir / 'traces.jsonl')
    judgments = read_rows(run_dir / 'judgments.jsonl')
    success = {}
    for trace in traces:
        success[trace['version']] = success.get(trace['version'], 0) + int(trace.get('status') == 'ok')
    rows = []
    for version in ('B0', 'B1', 'B2', 'B3', 'B4'):
        sub = judge_metrics_rows([row for row in judgments if row['version'] == version])
        rows.append({'version': version, 'successful_runs': success.get(version, 0), **sub,
                     'chat_calls': None, 'embed_calls': None, 'prompt_tokens': None,
                     'completion_tokens': None, 'cache_hit_tokens': None, 'cache_miss_tokens': None,
                     'peak_cost_cny': None, 'valley_cost_cny': None})
    return rows


def single_version_usage(run_dir):
    traces = read_rows(Path(run_dir) / 'traces.jsonl')
    versions = {trace['version'] for trace in traces}
    if len(versions) != 1:
        raise ValueError(f'{run_dir} holds versions {sorted(versions)}; expected one')
    usage = read_rows(Path(run_dir) / 'usage.jsonl')
    cursor = 0
    while cursor < len(usage) and usage[cursor].get('kind') == 'embed':
        cursor += 1  # dense index build; embedding is free
    return traces, usage[cursor:]


def run_table_seed123(run_dirs):
    traces, judgments, usage = [], [], {}
    for run_dir in run_dirs:
        part_traces, part_usage = single_version_usage(run_dir)
        version = part_traces[0]['version']
        traces += part_traces
        judgments += read_rows(Path(run_dir) / 'judged' / 'judgments.jsonl')
        usage.setdefault(version, []).extend(part_usage)
    success = {}
    for trace in traces:
        success[trace['version']] = success.get(trace['version'], 0) + int(trace.get('status') == 'ok')
    rows = []
    for version in ('B0', 'B1', 'B2', 'B3', 'B4'):
        sub = judge_metrics_rows([row for row in judgments if row['version'] == version])
        cost = usage_cost(usage.get(version, []))
        rows.append({'version': version, 'successful_runs': success.get(version, 0), **sub,
                     'chat_calls': sum(1 for r in usage.get(version, []) if r.get('kind') == 'chat'),
                     'embed_calls': sum(1 for r in usage.get(version, []) if r.get('kind') == 'embed'),
                     **cost})
    return rows


def judge_metrics_rows(rows):
    positives = [row for row in rows if row['top1'] is not None]
    pairs = sum(row['citation_pairs'] for row in rows)
    support = sum(row['supporting_pairs'] for row in rows)
    claims = sum(row['checkable_claims'] for row in rows)
    supported = sum(row['supported_claims'] for row in rows)
    return {
        'judged_runs': len(rows),
        'passed': sum(bool(row['passed']) for row in rows),
        'pass_rate': sum(bool(row['passed']) for row in rows) / len(rows) if rows else None,
        'positive_runs': len(positives),
        'top1_count': sum(bool(row['top1']) for row in positives),
        'top1': sum(bool(row['top1']) for row in positives) / len(positives) if positives else None,
        'citation_pairs': pairs,
        'supporting_pairs': support,
        'citation_accuracy': support / pairs if pairs else None,
        'checkable_claims': claims,
        'supported_claims': supported,
        'groundedness': supported / claims if claims else None,
        'missing_citations': sum(row['missing_citations'] for row in rows),
        'median_latency_ms': statistics.median(row['elapsed_ms'] for row in rows if row['elapsed_ms'] is not None)
        if rows else None,
    }


def matched_rows(b1_dirs, b4_run_dir):
    b1_judged, b1_traces = [], []
    b1_cost = {'prompt_tokens': 0, 'completion_tokens': 0, 'cache_hit_tokens': 0,
               'cache_miss_tokens': 0, 'peak_cost_cny': 0.0, 'valley_cost_cny': 0.0}
    for run_dir in b1_dirs:
        run_dir = Path(run_dir)
        b1_judged += read_rows(run_dir / 'judged' / 'judgments.jsonl')
        part_traces = [row for row in read_rows(run_dir / 'traces.jsonl') if row['version'] == 'B1x3']
        part_usage = read_rows(run_dir / 'usage.jsonl')
        for trace in part_traces:
            start, end = trace['usage_range']
            part = usage_cost(part_usage[start:end])
            for key in b1_cost:
                b1_cost[key] += part[key]
        b1_traces += part_traces
    b1_metrics = judge_metrics_rows([row for row in b1_judged if row['version'] == 'B1x3'])
    b4_traces, b4_usage = single_version_usage(b4_run_dir)
    b4_traces = [row for row in b4_traces if row['version'] == 'B4']
    b4_metrics = judge_metrics(Path(b4_run_dir) / 'judged', version='B4')
    b4_cost = usage_cost(b4_usage)
    b1_chat = sum(int(trace['generation_calls']) for trace in b1_traces)
    b4_chat = sum(int(trace['generation_calls']) for trace in b4_traces)
    b1_embed = 0  # B1x3 is BM25-only
    b4_embed = sum(1 for row in b4_usage if row.get('kind') == 'embed')
    return [
        {'arm': 'B1x3', 'source': 'new run', 'successful_runs': b1_metrics['judged_runs'],
         **b1_metrics, 'chat_calls': b1_chat, 'embed_calls': b1_embed, **b1_cost},
        {'arm': 'B4', 'source': 'reused from seed123 B4 run', 'successful_runs': b4_metrics['judged_runs'],
         **b4_metrics, 'chat_calls': b4_chat, 'embed_calls': b4_embed, **b4_cost},
    ]


def pct(value):
    return 'n/a' if value is None else f'{100*value:.1f}%'


def num(value):
    return 'n/a' if value is None else f'{value:,}'


def money(value):
    return 'n/a' if value is None else f'{value:.3f}'


def write_tables(out, dual, matched):
    out.mkdir(parents=True, exist_ok=True)
    (out / 'table1_dual_seed.json').write_text(json.dumps(dual, indent=2), encoding='utf-8')
    (out / 'table2_matched.json').write_text(json.dumps(matched, indent=2), encoding='utf-8')
    with (out / 'table1_dual_seed.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dual[0]))
        writer.writeheader()
        writer.writerows(dual)
    with (out / 'table2_matched.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(matched[0]))
        writer.writeheader()
        writer.writerows(matched)
    lines = ['# Table 1. Dual-seed B0-B4 (30 test questions)', '',
             '| Seed / run | Variant | ok | top1 | pass | citation | groundedness | missing | median ms | chat calls | prompt tok | completion tok | peak CNY | valley CNY |',
             '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for row in dual:
        lines.append('| {seed} | {version} | {ok} | {top1} | {passed}/{judged} ({rate}) | {cit} | {gr} | {miss} | {lat} | {chat} | {pt} | {ct} | {peak} | {valley} |'.format(
            seed=row['seed'], version=row['version'], ok=row['successful_runs'], top1=pct(row['top1']),
            passed=row['passed'], judged=row['judged_runs'], rate=pct(row['pass_rate']),
            cit=pct(row['citation_accuracy']), gr=pct(row['groundedness']), miss=row['missing_citations'],
            lat='n/a' if row['median_latency_ms'] is None else f"{row['median_latency_ms']:.1f}",
            chat=num(row['chat_calls']), pt=num(row['prompt_tokens']), ct=num(row['completion_tokens']),
            peak=money(row['peak_cost_cny']), valley=money(row['valley_cost_cny'])))
    lines += ['', '# Table 2. Matched budget, B1x3 vs B4 (30 test questions, cap 4 chat calls/question)', '',
              '| Arm | Source | ok | top1 | pass | citation | groundedness | missing | median ms | chat calls | embed calls | prompt tok | completion tok | peak CNY | valley CNY |',
              '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for row in matched:
        lines.append('| {arm} | {source} | {ok} | {top1} | {passed}/{judged} ({rate}) | {cit} | {gr} | {miss} | {lat} | {chat} | {embed} | {pt} | {ct} | {peak} | {valley} |'.format(
            arm=row['arm'], source=row['source'], ok=row['successful_runs'], top1=pct(row['top1']),
            passed=row['passed'], judged=row['judged_runs'], rate=pct(row['pass_rate']),
            cit=pct(row['citation_accuracy']), gr=pct(row['groundedness']), miss=row['missing_citations'],
            lat='n/a' if row['median_latency_ms'] is None else f"{row['median_latency_ms']:.1f}",
            chat=num(row['chat_calls']), embed=num(row['embed_calls']), pt=num(row['prompt_tokens']),
            ct=num(row['completion_tokens']), peak=money(row['peak_cost_cny']), valley=money(row['valley_cost_cny'])))
    (out / 'tables.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed42', type=Path, required=True)
    parser.add_argument('--seed123', type=Path, action='append', required=True)
    parser.add_argument('--b1x3', type=Path, action='append', required=True)
    parser.add_argument('--b4', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    dual = [dict(row, seed='42 archive') for row in run_table_seed42(args.seed42)]
    dual += [dict(row, seed='123 new') for row in run_table_seed123(args.seed123)]
    matched = matched_rows(args.b1x3, args.b4)
    write_tables(args.out, dual, matched)
    print((args.out / 'tables.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    main()
