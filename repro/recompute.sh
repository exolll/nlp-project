#!/usr/bin/env bash
# Offline recompute for the 2026-12-14 D10 package. No network, no model calls.
set -euo pipefail
cd "$(dirname "$0")/.."

if command -v py >/dev/null 2>&1; then PY=py; else PY=python; fi
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "== 1/3 Re-run judge on the new Seed 42 B1x3 runs =="
checked=0
for q in results/live-test-20261214-test-matched-b1x3-seed42-q/Q*; do
  name="$(basename "$q")"
  "$PY" code/experiments/judge_live.py --results "$q" \
    --gold code/experiments/gold_test.jsonl \
    --evidence code/experiments/evidence_ref.jsonl \
    --out "$TMP/$name/judged" >/dev/null
  cmp "$TMP/$name/judged/judgments.jsonl" "$q/judged/judgments.jsonl"
  checked=$((checked + 1))
done
[ "$checked" -eq 30 ] || { echo "expected 30 new runs, found $checked"; exit 1; }
echo "OK judged $checked new runs"

echo "== 2/3 Rebuild the original Table 1 / Seed 123 Table 2 =="
args=()
count=0
for d in results/live-test-20261212-test-matched-b1x3-q/Q*/; do
  if [ -f "$d/run.json" ]; then
    args+=(--b1x3 "$d")
    count=$((count + 1))
  fi
done
[ "$count" -eq 30 ] || { echo "expected 30 seed-123 B1x3 dirs, found $count"; exit 1; }
"$PY" repro/build_result_tables.py \
  --seed42 results/live-test-20261127/all \
  --seed123 results/live-test-20261212-test-seed123-B0 \
  --seed123 results/live-test-20261212-test-seed123-B1 \
  --seed123 results/live-test-20261212-test-seed123-B2 \
  --seed123 results/live-test-20261212-test-seed123-B3 \
  --seed123 results/live-test-20261212-test-seed123-B4 \
  --b4 results/live-test-20261212-test-seed123-B4 \
  --out "$TMP/old" "${args[@]}" >/dev/null

echo "== 3/3 Rebuild the dual-seed matched-budget tables =="
"$PY" repro/build_dual_seed_matched.py \
  --seed42-b1x3 results/live-test-20261214-test-matched-b1x3-seed42-q \
  --seed42-b4 results/live-test-20261127/all \
  --seed123-b1x3 results/live-test-20261212-test-matched-b1x3-q \
  --seed123-b4 results/live-test-20261212-test-seed123-B4 \
  --out "$TMP/new" >/dev/null

for f in tables.md table1_dual_seed.json table1_dual_seed.csv table2_matched.json table2_matched.csv; do
  cmp "repro/expected/$f" "$TMP/old/$f"
  echo "OK $f"
done
for f in tables_dual_seed.md table2_matched_dual_seed.json table2_matched_dual_seed.csv \
         table2_arm_summary.json table2_arm_summary.csv table2_paired.json table2_paired.csv; do
  cmp "repro/expected/$f" "$TMP/new/$f"
  echo "OK $f"
done
echo "All offline checks passed."
