# ProjectPilot | MDS5110 D10
Does planning search queries by requirement help developers choose a repository? On the same 30 tasks, B1 passed 25 and 22 across two runs. B0 passed 12 in each.

## Rebuild the reported metrics
Run **python reproduce.py** from this directory with Python 3.9+ and no network or API key. The script aggregates 360 saved judgments in scores.csv. It checks coverage and prints both runs. The repository includes the pipeline and prompt templates. Raw responses, individual ratings and third-party passage text stay in the course submission.

## Study design
Frozen snapshots of 23 repositories supply 545 passages. B0 uses one BM25 query. B1 plans multiple queries and fuses rankings. B2 adds dense search, B3 reviews the draft, and B4 searches again for missing evidence. B1x3 selects among three drafts without gold labels. B4 and B1x3 each allow up to four generation calls. B1x3 passed 20 vs 22 for B4 at seed 42, then 24 vs 21 at seed 123. B4 scored higher on grounding in both.

Pass includes five abstention tasks. Top-1 excludes them. Citation and grounding pool eligible counts before division. Both use reference-line overlap as a proxy for evidence support. Latency excludes indexing. Query plans can vary. The archived output cap is unverified. Actual calls and costs differ.

Model IDs: deepseek-ai/DeepSeek-V4-Flash and BAAI/bge-m3. Archive 2026-11-27, repeat 2026-12-12, supplemental run 2026-12-14.

## Source and full offline checks

- code/experiments/d10.py implements the variants. The same directory contains the judge, validator, questions, reference labels and data card. See code/data/manifest.jsonl for repository provenance. The evidence indexes omit passage text.
- code/backend contains supporting services and tests. This repository covers the frozen D10 experiment, separate from the live competition UI.
- repro/expected contains the reference tables. Use tables_dual_seed.md for the final matched comparison. The earlier single-run table is retained for verification.
- For full verification, copy results/, code/experiments/evidence_ref.jsonl and code/experiments/evidence_ref_dev.jsonl from the course Reproduction directory into the same relative paths. For dataset validation also restore code/data/D10-corpus-candidate-v1.zip. With Python 3.12 and Bash, run **bash repro/recompute.sh** at the repository root to replay the 30 supplemental judgments and compare all 12 table files.
- To check annotation agreement separately, place the course ratings.csv and agreement.csv beside check_ratings.py and run **python check_ratings.py**. Keep these files local.

The two runs have different dates and potentially different output limits. The ranking reversal cannot be attributed to the random seed alone. No usage data are available for archived B4.
