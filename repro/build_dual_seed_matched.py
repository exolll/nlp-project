"""Build the dual-seed matched-budget table from saved D10 logs (read-only)."""
import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for candidate in (HERE.parent / 'verify-20261212', HERE):
    if (candidate / 'build_result_tables.py').is_file():
        sys.path.insert(0, str(candidate))
        break
import build_result_tables as base  # noqa: E402

FIELDS = ['pass_rate', 'top1', 'citation_accuracy', 'groundedness', 'median_latency_ms',
          'chat_calls', 'prompt_tokens', 'completion_tokens', 'peak_cost_cny', 'valley_cost_cny']


def b1x3_row(run_root, source, seed):
    run_root = Path(run_root)
    qdirs = sorted(path for path in run_root.glob('Q*') if path.is_dir())
    if len(qdirs) != 30:
        raise SystemExit(f'{run_root}: expected 30 question dirs, found {len(qdirs)}')
    judged, traces = [], []
    cost = {'prompt_tokens': 0, 'completion_tokens': 0, 'cache_hit_tokens': 0,
            'cache_miss_tokens': 0, 'peak_cost_cny': 0.0, 'valley_cost_cny': 0.0}
    for qdir in qdirs:
        jpath = qdir / 'judged' / 'judgments.jsonl'
        if not jpath.is_file():
            raise SystemExit(f'{qdir}: missing judged/judgments.jsonl')
        part_judged = [row for row in base.read_rows(jpath) if row['version'] == 'B1x3']
        if len(part_judged) != 1:
            raise SystemExit(f'{qdir}: expected 1 B1x3 judgment, found {len(part_judged)}')
        part_traces = [row for row in base.read_rows(qdir / 'traces.jsonl')
                       if row['version'] == 'B1x3']
        if len(part_traces) != 1 or part_traces[0].get('status') != 'ok':
            raise SystemExit(f'{qdir}: invalid B1x3 trace')
        part_usage = base.read_rows(qdir / 'usage.jsonl')
        for trace in part_traces:
            start, end = trace['usage_range']
            part = base.usage_cost(part_usage[start:end])
            for key in cost:
                cost[key] += part[key]
        judged += part_judged
        traces += part_traces
    metrics = base.judge_metrics_rows(judged)
    return {'seed': seed, 'arm': 'B1x3', 'source': source,
            'successful_runs': metrics['judged_runs'], **metrics,
            'chat_calls': sum(int(t['generation_calls']) for t in traces),
            'embed_calls': 0, **cost}


def b4_archive_row(run_dir, seed):
    run_dir = Path(run_dir)
    traces = [row for row in base.read_rows(run_dir / 'traces.jsonl') if row['version'] == 'B4']
    judgments = [row for row in base.read_rows(run_dir / 'judgments.jsonl') if row['version'] == 'B4']
    if len(traces) != 30 or len(judgments) != 30:
        raise SystemExit(f'{run_dir}: expected 30 B4 traces/judgments')
    metrics = base.judge_metrics_rows(judgments)
    return {'seed': seed, 'arm': 'B4', 'source': 'reused from seed42 archive (2026-11-27; no usage log)',
            'successful_runs': metrics['judged_runs'], **metrics,
            'chat_calls': sum(int(t['generation_calls']) for t in traces),
            'embed_calls': None, 'prompt_tokens': None, 'completion_tokens': None,
            'cache_hit_tokens': None, 'cache_miss_tokens': None,
            'peak_cost_cny': None, 'valley_cost_cny': None}


def b4_run_row(run_dir, seed, source):
    run_dir = Path(run_dir)
    traces, usage = base.single_version_usage(run_dir)
    traces = [row for row in traces if row['version'] == 'B4']
    if len(traces) != 30:
        raise SystemExit(f'{run_dir}: expected 30 B4 traces')
    metrics = base.judge_metrics(run_dir / 'judged', version='B4')
    cost = base.usage_cost(usage)
    return {'seed': seed, 'arm': 'B4', 'source': source,
            'successful_runs': metrics['judged_runs'], **metrics,
            'chat_calls': sum(int(t['generation_calls']) for t in traces),
            'embed_calls': sum(1 for row in usage if row.get('kind') == 'embed'), **cost}


def summarize(rows, arm):
    subset = [row for row in rows if row['arm'] == arm]
    result = {'arm': arm, 'seeds': [row['seed'] for row in subset]}
    for field in FIELDS:
        values = [row[field] for row in subset if row[field] is not None]
        result[field] = {
            'n': len(values),
            'mean': statistics.mean(values) if values else None,
            'sd': statistics.stdev(values) if len(values) > 1 else None,
            'min': min(values) if values else None,
            'max': max(values) if values else None,
            'range': (max(values) - min(values)) if len(values) > 1 else None,
        }
    return result


def paired(rows):
    result = []
    for seed in ('42', '123'):
        b1 = next(row for row in rows if row['seed'] == seed and row['arm'] == 'B1x3')
        b4 = next(row for row in rows if row['seed'] == seed and row['arm'] == 'B4')
        row = {'seed': seed}
        for field in FIELDS:
            row[field] = (b1[field] - b4[field]
                          if b1[field] is not None and b4[field] is not None else None)
        row['passed_diff'] = b1['passed'] - b4['passed']
        row['top1_count_diff'] = b1['top1_count'] - b4['top1_count']
        result.append(row)
    return result


def pct(value):
    return 'n/a' if value is None else f'{100 * value:.1f}%'


def num(value):
    return 'n/a' if value is None else f'{value:,}'


def money(value):
    return 'n/a' if value is None else f'{value:.3f}'


def seconds(value):
    return 'n/a' if value is None else f'{value / 1000:.1f}'


def mean_sd(item, formatter, unit=''):
    if item['n'] == 0:
        return 'n/a'
    if item['n'] == 1:
        return f'{formatter(item["mean"])}{unit} (n=1)'
    return (f'{formatter(item["mean"])} ± {formatter(item["sd"])}{unit} '
            f'({formatter(item["min"])}–{formatter(item["max"])})')


def diff_fmt(value, kind):
    if value is None:
        return 'n/a'
    if kind == 'rate':
        return f'{100 * value:+.1f} pp'
    if kind == 'latency':
        return f'{value / 1000:+.1f} s'
    if kind == 'calls':
        return f'{value:+.0f}'
    if kind == 'tokens':
        return f'{value:+,.0f}'
    if kind == 'money':
        return f'{value:+.3f}'
    return f'{value:+.0f}'


def write(out, rows, summary, pairs, configs):
    out.mkdir(parents=True, exist_ok=True)
    (out / 'table2_matched_dual_seed.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    (out / 'table2_arm_summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    (out / 'table2_paired.json').write_text(json.dumps(pairs, indent=2), encoding='utf-8')
    for name, data in (('table2_matched_dual_seed.csv', rows),
                       ('table2_paired.csv', pairs)):
        with (out / name).open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    with (out / 'table2_arm_summary.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(['arm', 'metric', 'n', 'mean', 'sd', 'min', 'max', 'range'])
        for item in summary:
            for field in FIELDS:
                value = item[field]
                writer.writerow([item['arm'], field, value['n'], value['mean'], value['sd'],
                                 value['min'], value['max'], value['range']])
    lines = [
        '# Table 2. Matched budget, B1x3 vs B4, two seeds (30 test questions each, cap 4 chat calls/question)',
        '',
        'All rows use the frozen 30-question test set, gold, evidence references and `judge_live.py`.',
        '`B1x3` is BM25-only: one planner call plus three draft calls (sample seeds below); the selector uses no gold.',
        '`B4` is the reused four-call budget arm; the seed-42 B4 archive has no usage log.',
        '',
        '## 2a. Per-seed rows',
        '',
        '| Seed | Arm | Source | ok | Top-1 | Pass | Citation | Grounded | Median s | Chat calls | Embed calls | Prompt tok | Completion tok | Peak CNY | Valley CNY |',
        '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for row in rows:
        lines.append('| {seed} | {arm} | {source} | {ok} | {top1} | {passed}/{judged} ({rate}) | {cit} | {gr} | {lat} | {chat} | {embed} | {pt} | {ct} | {peak} | {valley} |'.format(
            seed=row['seed'], arm=row['arm'], source=row['source'], ok=row['successful_runs'],
            top1=pct(row['top1']), passed=row['passed'], judged=row['judged_runs'],
            rate=pct(row['pass_rate']), cit=pct(row['citation_accuracy']),
            gr=pct(row['groundedness']), lat=seconds(row['median_latency_ms']),
            chat=num(row['chat_calls']), embed=num(row['embed_calls']),
            pt=num(row['prompt_tokens']), ct=num(row['completion_tokens']),
            peak=money(row['peak_cost_cny']), valley=money(row['valley_cost_cny'])))
    lines += [
        '',
        '## 2b. Arm mean and variation across the two seeds',
        '',
        'Mean and sample SD across per-seed values; range is min-max. With n=2 these are descriptive only.',
        '',
        '| Arm | Seeds | Pass | Top-1 | Citation | Grounded | Median s | Chat calls | Peak CNY |',
        '|---|---|---|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for item in summary:
        lines.append('| {arm} | {seeds} | {pass} | {top1} | {cit} | {gr} | {lat} | {calls} | {cost} |'.format(
            arm=item['arm'], seeds=', '.join(item['seeds']),
            **{'pass': mean_sd(item['pass_rate'], lambda v: f'{100 * v:.1f}', ' pp'),
               'top1': mean_sd(item['top1'], lambda v: f'{100 * v:.1f}', ' pp'),
               'cit': mean_sd(item['citation_accuracy'], lambda v: f'{100 * v:.1f}', ' pp'),
               'gr': mean_sd(item['groundedness'], lambda v: f'{100 * v:.1f}', ' pp'),
               'lat': mean_sd(item['median_latency_ms'], lambda v: f'{v / 1000:.1f}', ' s'),
               'calls': mean_sd(item['chat_calls'], lambda v: f'{v:.0f}'),
               'cost': mean_sd(item['peak_cost_cny'], lambda v: f'{v:.3f}', ' CNY')}))
    lines += [
        '',
        '`B4` token and cost means use n=1 because the seed-42 archive has no usage log; they are not two-seed means.',
        '',
        '## 2c. Paired difference within each seed (B1x3 minus B4)',
        '',
        '| Seed | Pass diff | Top-1 diff | Citation diff | Grounded diff | Median s diff | Calls diff | Peak CNY diff |',
        '|---|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for row in pairs:
        lines.append('| {seed} | {passd} | {top1d} | {citd} | {grd} | {latd} | {calld} | {costd} |'.format(
            seed=row['seed'], passd=diff_fmt(row['pass_rate'], 'rate'),
            top1d=diff_fmt(row['top1'], 'rate'), citd=diff_fmt(row['citation_accuracy'], 'rate'),
            grd=diff_fmt(row['groundedness'], 'rate'), latd=diff_fmt(row['median_latency_ms'], 'latency'),
            calld=diff_fmt(row['chat_calls'], 'calls'), costd=diff_fmt(row['peak_cost_cny'], 'money')))
    lines += [
        '',
        '## Configuration and limits',
        '',
        '| Seed | B1x3 run | B4 run | B1x3 sample seeds | B1x3 max_tokens | B4 max_tokens |',
        '|---|---|---|---:|---|---|',
    ]
    for seed, item in configs.items():
        lines.append('| {seed} | {b1} | {b4} | {samples} | {b1mt} | {b4mt} |'.format(
            seed=seed, b1=item['b1x3'], b4=item['b4'], samples=item['sample_seeds'],
            b1mt=item['b1x3_max_tokens'], b4mt=item['b4_max_tokens']))
    lines += [
        '',
        '- Seed 42 B1x3 was run on 2026-12-14 with `max_tokens` unset to match the seed-42 B4 archive; seed 123 used 4096.',
        '- The seed-42 B4 archive does not record an output ceiling and has no usage log; its token/cost cells are n/a.',
        '- The 4,096 ceiling is non-binding in the observed runs: the largest content completion in the seed-123/B1x3 logs is 1,923 tokens; the longest seed-42 generated text is 4,871 characters (about 1.2k tokens).',
        '- Call ceiling is matched, but token usage, embedding work and retries are not exactly equal. Latency is descriptive because run dates and hosts differ.',
        '- `n = 30`; five abstention questions; one outcome moves the pass rate by 3.3 percentage points. No significance claims.',
        '',
    ]
    (out / 'tables_dual_seed.md').write_text('\n'.join(lines), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed42-b1x3', type=Path, required=True)
    parser.add_argument('--seed42-b4', type=Path, required=True)
    parser.add_argument('--seed123-b1x3', type=Path, required=True)
    parser.add_argument('--seed123-b4', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    rows = [
        b1x3_row(args.seed42_b1x3, 'new B1x3 run (2026-12-14)', '42'),
        b4_archive_row(args.seed42_b4, '42'),
        b1x3_row(args.seed123_b1x3, 'new B1x3 run (2026-12-12)', '123'),
        b4_run_row(args.seed123_b4, '123', 'reused from seed123 B4 run (2026-12-12)'),
    ]
    summary = [summarize(rows, 'B1x3'), summarize(rows, 'B4')]
    pairs = paired(rows)
    seed42_b1 = json.loads((args.seed42_b1x3 / 'Q08' / 'run.json').read_text(encoding='utf-8'))
    seed42_b4 = json.loads((args.seed42_b4 / 'run.json').read_text(encoding='utf-8'))
    seed123_b1 = json.loads((args.seed123_b1x3 / 'Q08' / 'run.json').read_text(encoding='utf-8'))
    seed123_b4 = json.loads((args.seed123_b4 / 'run.json').read_text(encoding='utf-8'))
    configs = {
        '42': {'b1x3': '2026-12-14, current code', 'b4': '2026-11-27 archive',
               'sample_seeds': seed42_b1.get('sample_seeds'),
               'b1x3_max_tokens': seed42_b1.get('max_tokens'),
               'b4_max_tokens': seed42_b4.get('max_tokens')},
        '123': {'b1x3': '2026-12-12, current code', 'b4': '2026-12-12, reused',
                'sample_seeds': seed123_b1.get('sample_seeds'),
                'b1x3_max_tokens': seed123_b1.get('max_tokens'),
                'b4_max_tokens': seed123_b4.get('max_tokens')},
    }
    write(args.out, rows, summary, pairs, configs)
    print((args.out / 'tables_dual_seed.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    main()
