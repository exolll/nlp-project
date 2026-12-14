# Table 2. Matched budget, B1x3 vs B4, two seeds (30 test questions each, cap 4 chat calls/question)

All rows use the frozen 30-question test set, gold, evidence references and `judge_live.py`.
`B1x3` is BM25-only: one planner call plus three draft calls (sample seeds below); the selector uses no gold.
`B4` is the reused four-call budget arm; the seed-42 B4 archive has no usage log.

## 2a. Per-seed rows

| Seed | Arm | Source | ok | Top-1 | Pass | Citation | Grounded | Median s | Chat calls | Embed calls | Prompt tok | Completion tok | Peak CNY | Valley CNY |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 42 | B1x3 | new B1x3 run (2026-12-14) | 30 | 76.0% | 20/30 (66.7%) | 70.6% | 94.4% | 136.9 | 120 | 0 | 436,401 | 177,220 | 2.436 | 1.218 |
| 42 | B4 | reused from seed42 archive (2026-11-27; no usage log) | 30 | 76.0% | 22/30 (73.3%) | 56.2% | 97.1% | 54.7 | 114 | n/a | n/a | n/a | n/a | n/a |
| 123 | B1x3 | new B1x3 run (2026-12-12) | 30 | 84.0% | 24/30 (80.0%) | 58.1% | 89.5% | 103.0 | 120 | 0 | 447,510 | 180,839 | 2.605 | 1.303 |
| 123 | B4 | reused from seed123 B4 run (2026-12-12) | 30 | 72.0% | 21/30 (70.0%) | 67.3% | 94.1% | 98.7 | 113 | 96 | 513,636 | 153,965 | 2.905 | 1.453 |

## 2b. Arm mean and variation across the two seeds

Mean and sample SD across per-seed values; range is min-max. With n=2 these are descriptive only.

| Arm | Seeds | Pass | Top-1 | Citation | Grounded | Median s | Chat calls | Peak CNY |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| B1x3 | 42, 123 | 73.3 ± 9.4 pp (66.7–80.0) | 80.0 ± 5.7 pp (76.0–84.0) | 64.3 ± 8.9 pp (58.1–70.6) | 92.0 ± 3.5 pp (89.5–94.4) | 119.9 ± 24.0 s (103.0–136.9) | 120 ± 0 (120–120) | 2.520 ± 0.120 CNY (2.436–2.605) |
| B4 | 42, 123 | 71.7 ± 2.4 pp (70.0–73.3) | 74.0 ± 2.8 pp (72.0–76.0) | 61.8 ± 7.8 pp (56.2–67.3) | 95.6 ± 2.1 pp (94.1–97.1) | 76.7 ± 31.1 s (54.7–98.7) | 114 ± 1 (113–114) | 2.905 CNY (n=1) |

`B4` token and cost means use n=1 because the seed-42 archive has no usage log; they are not two-seed means.

## 2c. Paired difference within each seed (B1x3 minus B4)

| Seed | Pass diff | Top-1 diff | Citation diff | Grounded diff | Median s diff | Calls diff | Peak CNY diff |
|---|---:|---:|---:|---:|---:|---:|---:|
| 42 | -6.7 pp | +0.0 pp | +14.3 pp | -2.6 pp | +82.2 s | +6 | n/a |
| 123 | +10.0 pp | +12.0 pp | -9.2 pp | -4.6 pp | +4.2 s | +7 | -0.300 |

## Configuration and limits

| Seed | B1x3 run | B4 run | B1x3 sample seeds | B1x3 max_tokens | B4 max_tokens |
|---|---|---|---:|---|---|
| 42 | 2026-12-14, current code | 2026-11-27 archive | [42, 43, 44] | None | None |
| 123 | 2026-12-12, current code | 2026-12-12, reused | [123, 124, 125] | 4096 | 4096 |

- Seed 42 B1x3 was run on 2026-12-14 with `max_tokens` unset to match the seed-42 B4 archive; seed 123 used 4096.
- The seed-42 B4 archive does not record an output ceiling and has no usage log; its token/cost cells are n/a.
- The 4,096 ceiling is non-binding in the observed runs: the largest content completion in the seed-123/B1x3 logs is 1,923 tokens; the longest seed-42 generated text is 4,871 characters (about 1.2k tokens).
- Call ceiling is matched, but token usage, embedding work and retries are not exactly equal. Latency is descriptive because run dates and hosts differ.
- `n = 30`; five abstention questions; one outcome moves the pass rate by 3.3 percentage points. No significance claims.
