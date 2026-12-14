"""Aggregate frozen, de-identified scoring records using the Python standard library."""
import csv
import statistics
from pathlib import Path

rows = list(csv.DictReader(Path(__file__).with_name("scores.csv").open(encoding="utf8")))
assert len(rows) == 360
questions = {r["question_id"] for r in rows}
assert len(questions) == 30
print("Seed Method Pass   Top1%  Cite% Ground% Median(s)")
for seed in ("42", "123"):
    for method in ("B0", "B1", "B2", "B3", "B4", "B1x3"):
        group = [r for r in rows if r["seed"] == seed and r["method"] == method]
        assert len(group) == 30 and {r["question_id"] for r in group} == questions
        eligible = [r for r in group if r["top1"]]
        assert len(eligible) == 25
        passed = sum(r["passed"] == "True" for r in group)
        top = 100 * sum(r["top1"] == "True" for r in eligible) / len(eligible)
        def total(field):
            return sum(int(r[field]) for r in group)
        cite = 100 * total("supporting_pairs") / total("citation_pairs")
        ground = 100 * total("supported_claims") / total("checkable_claims")
        seconds = statistics.median(float(r["elapsed_ms"]) for r in group) / 1000
        print(f"{seed:4} {method:6} {passed}/30 {top:6.1f} {cite:6.1f} {ground:6.1f} {seconds:8.1f}")
