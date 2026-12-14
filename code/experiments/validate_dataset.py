"""Reject malformed or unloadable D10 datasets before any experiment run."""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'backend'))

from app.schemas.requirements import RequirementRevision
from app.services.deep_review_logic import normalized_readme_bytes
from experiments.d10 import corpus

EXPECTED_ZIP_SHA256 = '38f579929f52495a6303338dfaf17f49f551c4eb7f006bd9fc60acb6f3bbb2ff'
EXPECTED_MANIFEST_SHA256 = '8282fdd9d13d7a33281be2a4c330559e87aa5739216077094b319af7bbfd8674'
EXPECTED_FILES = 27
EXPECTED_REPOS = 23
EXPECTED_CHUNKS = 545
EXPECTED_QUESTIONS = 30


def read_rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def normalized(text):
    return re.sub(r'[\W_]+', '', text.lower(), flags=re.UNICODE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, default=ROOT / 'data' / 'D10-corpus-candidate-v1.zip')
    parser.add_argument('--questions', type=Path, default=ROOT / 'experiments' / 'questions_test.jsonl')
    parser.add_argument('--gold', type=Path, default=ROOT / 'experiments' / 'gold_test.jsonl')
    parser.add_argument('--evidence', type=Path, default=ROOT / 'experiments' / 'evidence_ref.jsonl')
    parser.add_argument('--dev', type=Path, default=ROOT / 'experiments' / 'questions_dev.jsonl')
    parser.add_argument('--out', type=Path, default=ROOT / 'experiments' / 'validation_report.json')
    args = parser.parse_args()
    errors = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    zip_hash = hashlib.sha256(args.corpus.read_bytes()).hexdigest()
    check(zip_hash == EXPECTED_ZIP_SHA256, f'corpus ZIP hash mismatch: {zip_hash}')
    chunks, manifest_hash = corpus(args.corpus)
    check(manifest_hash == EXPECTED_MANIFEST_SHA256, f'manifest hash mismatch: {manifest_hash}')
    check(len(chunks) == EXPECTED_CHUNKS, f'chunk count changed: {len(chunks)}')
    with ZipFile(args.corpus) as archive:
        manifest = [json.loads(line) for line in archive.read('manifest.jsonl').decode().splitlines() if line.strip()]
        check(len(manifest) == EXPECTED_FILES, f'file count changed: {len(manifest)}')
        check(len({row['repository'] for row in manifest}) == EXPECTED_REPOS, 'repository count changed')
        by_repo = {}
        for row in manifest:
            by_repo.setdefault(row['repository'], []).append(row)

    questions = read_rows(args.questions)
    gold = read_rows(args.gold)
    evidence = read_rows(args.evidence)
    check(len(questions) == EXPECTED_QUESTIONS, f'question count changed: {len(questions)}')
    check(len(gold) == EXPECTED_QUESTIONS, f'gold count changed: {len(gold)}')
    check(len({row['question_id'] for row in questions}) == len(questions), 'duplicate question IDs')
    check({row['question_id'] for row in questions} == {row['question_id'] for row in gold}, 'question/gold ID mismatch')
    check(all(re.fullmatch(r'Q\d{2}', row['question_id']) for row in questions), 'bad question ID format')

    evidence_by_id = {}
    seen_revision, seen_task, seen_item = set(), set(), set()
    for row in evidence:
        eid = row['evidence_id']
        check(eid not in evidence_by_id, f'duplicate evidence ID: {eid}')
        evidence_by_id[eid] = row
        sources = by_repo.get(row['repository'], [])
        source = next((item for item in sources
                       if item['path'] == row['path'] and item['commit_sha'] == row['commit_sha']), None)
        check(source is not None, f'{eid}: evidence source not in manifest')
        if source is None:
            continue
        with ZipFile(args.corpus) as archive:
            data = normalized_readme_bytes(archive.read(source['snapshot_path']))
        lines = data.decode().split('\n')
        check(1 <= row['line_start'] <= row['line_end'] <= len(lines), f'{eid}: line range out of bounds')
        expected = '\n'.join(lines[row['line_start'] - 1:row['line_end']]).strip()
        check(row['text'].strip() == expected, f'{eid}: evidence text does not match frozen file')
        check(row['commit_sha'] in row['url'], f'{eid}: URL is not commit-pinned')
        check(bool(row['text'].strip()), f'{eid}: empty evidence text')

    dev = read_rows(args.dev)
    dev_texts = set()
    dev_features = set()
    for row in dev:
        revision = row['revision']
        requirements = revision['requirements']
        dev_features.update(normalized(text) for text in requirements.get('required_features') or [])
        dev_texts.update(normalized(requirements.get(key) or '')
                         for key in ('project_topic', 'project_description'))
    seen_question_text, seen_feature_set = set(), set()
    gold_by_id = {row['question_id']: row for row in gold}
    negatives = comparisons = 0
    for row in questions:
        qid = row['question_id']
        revision = row['revision']
        try:
            parsed = RequirementRevision.model_validate(revision)
        except Exception as exc:
            errors.append(f'{qid}: schema rejection: {type(exc).__name__}')
            continue
        check(parsed.status == 'confirmed' and parsed.confirmed_at is not None, f'{qid}: revision not confirmed')
        check(str(parsed.revision_id) not in seen_revision, f'{qid}: duplicate revision_id')
        check(str(parsed.task_id) not in seen_task, f'{qid}: duplicate task_id')
        seen_revision.add(str(parsed.revision_id))
        seen_task.add(str(parsed.task_id))
        for item in parsed.requirement_items:
            check(str(item.requirement_item_id) not in seen_item, f'{qid}: duplicate requirement_item_id')
            seen_item.add(str(item.requirement_item_id))
        features = parsed.requirements.required_features or []
        check([item.text for item in parsed.requirement_items] == features,
              f'{qid}: requirement_items do not match required_features')
        check(bool(features), f'{qid}: no required features')
        raw = row.get('question', '')
        check(bool(raw.strip()), f'{qid}: empty question')
        check(normalized(raw) not in dev_texts, f'{qid}: question duplicates a dev question')
        check(normalized(raw) not in seen_question_text, f'{qid}: duplicate question text')
        seen_question_text.add(normalized(raw))
        feature_set = tuple(normalized(text) for text in features)
        check(feature_set not in seen_feature_set, f'{qid}: duplicate requirement set')
        seen_feature_set.add(feature_set)
        check(not any(normalized(text) in dev_features for text in features),
              f'{qid}: requirement text duplicates a dev requirement')
        scope = row.get('source_scope')
        if scope:
            check(set(scope) <= {'repository', 'path'}, f'{qid}: unsupported scope fields')
            check(any(item['repository'] == scope.get('repository') and item['path'] == scope.get('path')
                      for item in manifest), f'{qid}: source_scope not in corpus')
        gold_row = gold_by_id[qid]
        acceptable = gold_row.get('acceptable_repositories', [])
        check(set(acceptable) <= set(by_repo), f'{qid}: acceptable repository outside corpus')
        check(gold_row.get('passing_rule', '').strip(), f'{qid}: empty passing rule')
        check(bool(gold_row.get('top1_rule', '').strip()), f'{qid}: empty top-1 rule')
        refs = gold_row.get('reference_evidence_ids', [])
        check(bool(refs), f'{qid}: no reference evidence')
        check(all(ref in evidence_by_id for ref in refs), f'{qid}: reference evidence missing')
        if not acceptable:
            negatives += 1
            check(scope is not None, f'{qid}: negative case must be scoped')
        elif qid >= 'Q41':
            comparisons += 1
            check(len(refs) >= 2, f'{qid}: comparison needs both evidence spans')
        else:
            check(len(acceptable) == 1 and len(refs) == 1, f'{qid}: single-repo case shape')
            if refs and refs[0] in evidence_by_id:
                check(evidence_by_id[refs[0]]['repository'] == acceptable[0],
                      f'{qid}: acceptable repo does not match evidence repo')
            check(acceptable[0].lower() not in raw.lower(),
                  f'{qid}: single-repo gold repository leaks into question')
        check('gold' not in row, f'{qid}: gold leakage field in question row')

    check(negatives == 5, f'expected 5 negative cases, got {negatives}')
    check(comparisons == 5, f'expected 5 comparison cases, got {comparisons}')
    check(all(datetime.fromisoformat(row['revision']['confirmed_at'].replace('Z', '+00:00')).tzinfo
              for row in questions), 'confirmed_at missing timezone')

    report = {
        'status': 'ok' if not errors else 'failed',
        'corpus': {'zip_sha256': zip_hash, 'manifest_sha256': manifest_hash,
                   'files': len(manifest), 'repositories': len(by_repo), 'chunks': len(chunks)},
        'questions': len(questions), 'gold': len(gold), 'evidence': len(evidence),
        'negative_cases': negatives, 'comparison_cases': comparisons,
        'errors': errors,
    }
    args.out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == '__main__':
    main()