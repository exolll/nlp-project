"""Summarize a live D10 run and emit a citation review worksheet."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'backend'))

from experiments.d10 import VERSIONS, corpus  # noqa: E402


def rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def main(results, corpus_path, questions_path, gold_path, out):
    chunks, corpus_hash = corpus(corpus_path)
    chunk_repo = {key: value['repository'] for key, value in chunks.items()}
    questions = {row['question_id']: row for row in rows(questions_path)}
    gold = {row['question_id']: row for row in rows(gold_path)}
    recs = rows(Path(results) / 'recommendations.jsonl')
    traces = {(row['run_id'], row['version'], row['question_id']): row
              for row in rows(Path(results) / 'traces.jsonl')}

    lines = ['# D10 live run review worksheet', '',
             f'- results: `{results}`', f'- corpus manifest sha256: `{corpus_hash}`', '']
    summary = {}
    for version in VERSIONS:
        rows_v = [r for r in recs if r['version'] == version and r['mode'] == 'live']
        ok = [r for r in rows_v if r['status'] == 'ok']
        top1 = [bool(r['recommendations'] and r['recommendations'][0]['repository']
                     in gold[r['question_id']]['acceptable_repositories'])
                for r in ok if gold[r['question_id']]['acceptable_repositories']]
        hits = []
        calls = []
        for r in ok:
            trace = traces[(r['run_id'], r['version'], r['question_id'])]
            first = {chunk_repo[key] for key in trace.get('first_pass', [])}
            acceptable = set(gold[r['question_id']]['acceptable_repositories'])
            if acceptable:
                hits.append(bool(first & acceptable))
            calls.append(trace.get('generation_calls', 0))
        summary[version] = {
            'runs': len(rows_v), 'ok': len(ok),
            'top1': f"{sum(top1)}/{len(top1)}" if top1 else 'n/a',
            'first_pass_hit': f"{sum(hits)}/{len(hits)}" if hits else 'n/a',
            'median_ms': sorted(traces[(r['run_id'], r['version'], r['question_id'])]['elapsed_ms']
                                for r in ok)[len(ok)//2] if ok else None,
            'mean_calls': round(sum(calls)/len(calls), 2) if calls else None,
        }
    lines += ['## Version summary', '',
              '| version | runs | ok | top1 | first-pass hit | median ms | mean calls |',
              '|---|---:|---:|---:|---:|---:|---:|']
    for version, row in summary.items():
        lines.append(f"| {version} | {row['runs']} | {row['ok']} | {row['top1']} | "
                     f"{row['first_pass_hit']} | {row['median_ms']} | {row['mean_calls']} |")
    lines.append('')

    for version in VERSIONS:
        for result in [r for r in recs if r['version'] == version and r['mode'] == 'live']:
            trace = traces[(result['run_id'], result['version'], result['question_id'])]
            first = sorted({chunk_repo[key] for key in trace.get('first_pass', [])})
            lines += [f"## {result['question_id']} {version}", '',
                      f"- status: `{result['status']}`", f"- elapsed_ms: {trace.get('elapsed_ms')}",
                      f"- generation_calls: {trace.get('generation_calls')}",
                      f"- first_pass repos: {', '.join(first) or '(none)'}",
                      f"- citation_errors: {len(trace.get('citation_errors', []))}",
                      f"- review: {trace.get('review', {}).get('status')}",
                      f"- repair: {trace.get('repair', {}).get('status')}",
                      f"- conclusion: {result.get('conclusion')}", '']
            for rec in result.get('recommendations', []):
                lines.append(f"### {rec['repository']} (hard_conditions_met={rec['hard_conditions_met']})")
                lines.append('')
                for assessment in rec['assessments']:
                    item = questions[result['question_id']]['revision']['requirement_items']
                    text = next((i['text'] for i in item if i['requirement_item_id'] == assessment['item_id']), '')
                    lines.append(f"- item: {text}")
                    lines.append(f"- status: {assessment['status']}")
                    if not assessment['citations']:
                        lines.append('- citations: (none)')
                    for cite in assessment['citations']:
                        excerpt = ' '.join(cite['text'].split())[:360]
                        lines.append(f"- cite: `{cite['chunk_id']}` {cite['path']} "
                                     f"L{cite['line_start']}-L{cite['line_end']}")
                        lines.append(f"  > {excerpt}")
                    lines.append('')
    out = Path(out)
    out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (out.with_suffix('.json')).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main(*sys.argv[1:6])