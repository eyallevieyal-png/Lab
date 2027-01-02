# Experiment 15 results: static admission Stage A

Verdict (frozen protocol at e03ef6144ba9f7c2cb660b8e621e2a57cbda29f9):
**POSITIVE-ALL** for static admission (m=1 sketch) vs LRU, and
**"most of the benefit" FALSIFIED** in this simulator: share_static
< 0.50 in all 4 informative cells (majority rule). Exploratory,
synthetic development traces only; not LLM-serving evidence. E1 stays
BLOCKED, Admission-First stays FAIL. Not reviewed yet.

## Provenance
- One complete CPU run (jobs=4, 0 GPU, $0), gates G1/G2 PASS inside
  --run, EXP6B_SIMULATOR unset, simulator sha256
  0334a9fd4ebf53d67cd55127e52aae2b3fdfc7e9417c180a15ba16c719c1da20.
- Raw first: raw_counters_exp15.json (136,948 bytes, sha256
  76d3f9d69e7129a675a01cf28cb3e067a2b9333575c376fce0d09b68a37651bf)
  pushed via relay at commit 85f705e20f2e8e2f9d7f1353d945cb963d3b6694
  before any analysis; relay file hashes matched local bytes.
- Integrity check (separate, read-only) VALID: gates, capacity 4096,
  24 traces, exact cells/seeds, D3/D2 replacement events, counter
  bounds/w1/scored, same-trace fields, unlimited ceiling, drift
  pairing snapshots D2 and D3. Drift comparison not void.
- Analysis only via stage_a.py --analyze with the committed raw
  sha256, under the frozen rules and STAGE_A_READING_RULES.md.
- Attempts 1-4 produced no raw file and no seen results (timeout,
  VM restarts, detached process lost); see STAGE_A_ATTEMPTS.md.

## Cells (C=4096, 6 paired seeds/cell, CSR; pp = percentage points)
| cell | LRU | static | exact | ARC | unlimited | static-LRU pp [95% t CI] | share_static | share_arc |
|---|---|---|---|---|---|---|---|---|
| D2 drift on  | 0.2199 | 0.2423 | 0.2478 | 0.2619 | 0.2732 | +2.236 [1.990, 2.483] | 0.420 | 0.787 |
| D2 drift off | 0.2187 | 0.2414 | 0.2464 | 0.2620 | 0.2723 | +2.272 [1.877, 2.667] | 0.424 | 0.809 |
| D3 drift on  | 0.1384 | 0.1833 | 0.2745 | 0.2854 | 0.3794 | +4.489 [4.188, 4.790] | 0.186 | 0.610 |
| D3 drift off | 0.1359 | 0.1838 | 0.2715 | 0.2826 | 0.3748 | +4.794 [4.384, 5.203] | 0.201 | 0.614 |

All four cells informative (headroom 5.33/5.36/24.10/23.89 pp) and
positive (paired mean > 0, CI lower bound > 0): each cell is a gain,
none unresolved, none harm. Per-seed share_static (ratio per seed):
D2 on 0.382 0.401 0.461 0.435 0.443 0.391 (mean 0.419);
D2 off 0.325 0.398 0.506 0.473 0.428 0.408 (mean 0.423);
D3 on 0.198 0.193 0.201 0.165 0.176 0.184 (mean 0.186);
D3 off 0.218 0.215 0.217 0.177 0.178 0.201 (mean 0.201).
The share has no interval; no cell is near 0.50 except one D2-off seed.

## Reading
- Fixed sketch admission helps in every cell (+2.2 to +4.8 pp over
  LRU) but captures only 19-42% of the unlimited-minus-LRU headroom,
  while ARC captures 61-81%. As stated for this simulator, fixed
  filtering does not give most of the benefit.
- Supplementary exact-count arm: share 0.52/0.52 (D2) and 0.56/0.57
  (D3); exact-minus-static +0.55/+0.50 pp (D2) and +9.12/+8.77 pp
  (D3). The large D3 gap points at sketch noise/ageing in the sketch
  arm, not at fixed filtering in general; the exact arm is
  report-only, no threshold was set for it, and it does not change
  the verdict. Orphan mean is 0.25-0.36 for static_m1 vs ~0.0001 for
  exact/LRU/ARC, recorded in the analysis JSON.
- Limits: per-cell 95% t intervals (df=5), no multiplicity
  correction; ROBUST not claimable from Stage A (needs Stage B
  m-grid); D2 drift on/off share 44% of scored requests, so the four
  cells are not four independent confirmations; simulator only,
  synthetic development traces, one capacity (4096), two families.
