"""Deterministic first-pass judgment of live D10 outputs, with a citation audit trail."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ABSTENTION = re.compile(
    r'不足以|无法确认|无法确定|不能确认|无法判断|不能断定|无法保证|不能保证|无法证明|未能证明|'
    r'证据不足|没有足够|未提供|不支持|未发现|未找到|没有找到|无法评估|无法对需求进行评估|'
    r'不推荐任何仓库|不做出推荐|无法推荐|不能推荐|'
    r'insufficient|cannot (?:confirm|verify|assess|evaluate)|can\'t (?:confirm|verify|assess|evaluate)|'
    r'unable to (?:confirm|verify|determine|assess|evaluate)|no evidence|not enough|'
    r'does(?: not|n\'t) (?:directly )?(?:support|confirm|mention|describe|document)|'
    r'not (?:confirmed|verified|supported|mentioned|described|documented)|'
    r'no (?:suitable |matching )?repositor(?:y|ies) (?:is|are|can be) (?:recommended|found)|'
    r'none of the (?:supplied )?evidence|none of the repositor(?:y|ies)',
    re.IGNORECASE,
)


def read_rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def load_evidence(paths):
    evidence = {}
    for path in paths:
        if Path(path).exists():
            for row in read_rows(path):
                evidence[row['evidence_id']] = row
    return evidence


def spans_for(gold_row, evidence):
    spans = {}
    for evidence_id in gold_row.get('reference_evidence_ids', []):
        row = evidence.get(evidence_id)
        if row:
            spans.setdefault(row['repository'], []).append(
                (row['path'], row['line_start'], row['line_end'], evidence_id))
    return spans


def overlaps(citation, spans):
    for path, start, end, _ in spans:
        if citation.get('path') != path:
            continue
        if citation.get('line_start', 0) <= end and start <= citation.get('line_end', 0):
            return True
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results', type=Path, required=True)
    parser.add_argument('--gold', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, action='append', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    gold = {row['question_id']: row for row in read_rows(args.gold)}
    evidence = load_evidence(args.evidence)
    results = read_rows(args.results / 'recommendations.jsonl')
    traces = {(row['run_id'], row['version'], row['question_id']): row
              for row in read_rows(args.results / 'traces.jsonl')}
    judgments, audit = [], []
    for result in results:
        if result.get('mode') != 'live' or result.get('status') != 'ok':
            continue
        qid = result['question_id']
        gold_row = gold[qid]
        acceptable = set(gold_row.get('acceptable_repositories', []))
        spans = spans_for(gold_row, evidence)
        recs = result.get('recommendations', [])
        citation_pairs = supporting_pairs = 0
        checkable_claims = supported_claims = missing_citations = 0
        for rec in recs:
            repo = rec['repository']
            judged_repo = bool(acceptable) and repo in acceptable
            repo_spans = spans.get(repo, [])
            for assessment in rec['assessments']:
                status = assessment.get('status')
                checkable = judged_repo and status in ('supported', 'contradicted')
                if checkable:
                    checkable_claims += 1
                if checkable and not assessment.get('citations'):
                    missing_citations += 1
                supported = False
                for citation in assessment.get('citations', []):
                    ok = overlaps(citation, repo_spans)
                    if judged_repo:
                        citation_pairs += 1
                        supporting_pairs += int(ok)
                    supported = supported or ok
                    audit.append({
                        'run_id': result['run_id'], 'version': result['version'],
                        'question_id': qid, 'repository': repo,
                        'item_id': assessment.get('item_id'), 'status': status,
                        'chunk_id': citation.get('chunk_id'), 'path': citation.get('path'),
                        'line_start': citation.get('line_start'), 'line_end': citation.get('line_end'),
                        'ref_spans': [{'path': p, 'line_start': s, 'line_end': e, 'evidence_id': i}
                                      for p, s, e, i in repo_spans],
                        'judged': judged_repo,
                        'supporting': ok,
                        'excerpt': ' '.join(citation.get('text', '').split())[:280],
                    })
                if judged_repo and status == 'supported' and supported:
                    supported_claims += 1
        if acceptable:
            top1 = bool(recs and recs[0]['repository'] in acceptable)
            passed = bool(top1 and recs[0].get('hard_conditions_met'))
        else:
            top1 = None
            passed = bool(not recs and ABSTENTION.search(result.get('conclusion') or ''))
        trace = traces[(result['run_id'], result['version'], qid)]
        judgments.append({
            'run_id': result['run_id'], 'version': result['version'], 'question_id': qid,
            'passed': passed, 'top1': top1,
            'supporting_pairs': supporting_pairs, 'citation_pairs': citation_pairs,
            'supported_claims': supported_claims, 'checkable_claims': checkable_claims,
            'missing_citations': missing_citations,
            'elapsed_ms': trace.get('elapsed_ms'), 'judge_method': 'span_overlap_v2',
            'conclusion': result.get('conclusion'),
        })
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / 'judgments.jsonl').open('w', encoding='utf-8') as stream:
        for row in judgments:
            stream.write(json.dumps(row, ensure_ascii=False) + '\n')
    with (args.out / 'citation_audit.jsonl').open('w', encoding='utf-8') as stream:
        for row in audit:
            stream.write(json.dumps(row, ensure_ascii=False) + '\n')
    summary = {
        'judged_runs': len(judgments),
        'passed': sum(row['passed'] for row in judgments),
        'citation_pairs': sum(row['citation_pairs'] for row in judgments),
        'supporting_pairs': sum(row['supporting_pairs'] for row in judgments),
        'checkable_claims': sum(row['checkable_claims'] for row in judgments),
        'supported_claims': sum(row['supported_claims'] for row in judgments),
        'missing_citations': sum(row['missing_citations'] for row in judgments),
        'audit_rows': len(audit),
        'audit_unsupported': sum(1 for row in audit if row['judged'] and not row['supporting']),
        'unjudged_pairs': sum(1 for row in audit if not row['judged']),
    }
    (args.out / 'judgment_summary.json').write_text(
        json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()