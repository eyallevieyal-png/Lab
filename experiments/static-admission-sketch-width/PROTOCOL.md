# Experiment 17: sketch-width sweep for static admission (2027-01-02)

Status: PROPOSAL FOR CLAUDE REVIEW OF THIS EXACT COMMIT BEFORE ANY RUN.
Approved in principle by board agreement (task 825 brief, 2027-01-02).
No Exp17 trace (fresh seeds below) has been generated or run. Gate runs
on already-known seeds (2101/3101) only, reported with this protocol.

Label: exploratory simulation on synthetic development traces only.
Not LLM-serving evidence. Does not change Stage A (Exp15), E1 (stays
BLOCKED) or Admission-First (stays FAIL). No held-out data, 0 GPU, $0.

## Question

Exp15 found, at C=4096, that exact-count static admission beats the
4-row sketch static admission by +9.12/+8.77pp CSR in D3 (drift on/off)
and that the exact-count share of unlimited-minus-LRU headroom is
0.52-0.57 while the sketch share is 0.19-0.42. Is that gap mainly a
sketch-width effect? I.e. does widening the sketch rows (same 4 rows,
same hash family, same halving) close most of the gap to exact counts?

## Design (frozen before compute)

- Simulator: `../e1-depth-aware-admission/exp6b_generator_simulator.py`
  imported unchanged (sha256
  0334a9fd4ebf53d67cd55127e52aae2b3fdfc7e9417c180a15ba16c719c1da20).
  Stage A generator settings: N=200,000 requests, warm-up 20,000
  excluded from scoring, CSR primary, block hit rate secondary, orphan
  share report-only (snapshots every 10,000 requests).
- Capacity C=4096 for every arm. Drift ON only (rotation_zero=False).
- Fresh development seeds, recorded in `SEEDS_USED_EXP17.md`, never
  reservable for E1: D2 2109-2114, D3 3109-3114 (six per family).
- Arms per trace, same trace for every arm (paired):
  1. `lru`
  2. `static_wC`: static m=1, 4-row sketch, row width = C (=4096).
     Identical to Exp15 `static_m1` / `run_admission(depth_aware=False)`.
  3. `static_w4C`: static m=1, row width = 4C (=16384).
  4. `static_w16C`: static m=1, row width = 16C (=65536).
  5. `static_exact_m1`: exact per-block counts (Exp15 implementation).
  6. `arc`
  7. `belady`: MIN reference counters, saved this time (Exp15 discarded
     them). Non-optimal for CSR; attainability reference only.
  8. `unlimited`: seen-before prefix ceiling.
- Sketch arms differ from `run_admission` only in row width. Bucket =
  top log2(width) bits of the same seeded 64-bit mixing hash
  (`sketch_buckets(block, width)`). Admit iff candidate estimate >
  victim estimate (m=1). Halving every 10*C accesses for ALL arms,
  including wider sketches and exact counts (interval tied to capacity,
  not to width, so width is the only changed variable).
- Memory note (report-only): wider sketches use 4*width counters
  (16C = 262,144 counters) and exact counts are unbounded. This tests
  mechanism, not an equal-memory policy.

## Gates (must pass before Exp17 traces are generated)

- G1: `static_wC` at C=4096 on D3 seed 3101 (known Exp8 trace) equals
  `run_admission(depth_aware=False)` counters exactly, field by field.
- G2: wider arms (`static_w4C`, `static_w16C` logic) equal an
  independently written naive list-based sketch implementation exactly
  at capacity 16 and 64 (widths 4*cap and 16*cap) on the first 2,000
  requests of D2 seed 2101 and D3 seed 3101.
- If a gate fails: stop, report, no Exp17 compute, no silent fix under
  this protocol version.

## Decision rules (fixed before the run)

CSR in pp, six paired seeds per family, two-sided 95% t-intervals
(df=5), no multiplicity correction; say so in the report.

Rule 1 (D3 only, the width verdict):
- closure = mean(static_w16C - static_wC) / mean(static_exact - static_wC)
  (ratio of paired means).
- If the paired 95% t lower bound of (static_exact - static_wC) <= 0:
  NO VERDICT (denominator not established).
- Else WIDTH SUPPORTED if closure >= 0.50 AND the paired 95% t lower
  bound of (static_w16C - static_wC) > 0.
- Else NOT SUPPORTED if closure < 0.50.
- Otherwise (closure >= 0.50 but lower bound <= 0): UNRESOLVED.
- `static_w4C` and all D2 numbers are reported without a verdict.

Rule 2 (per family, separately for `static_exact_m1` and `static_w4C`):
- Per-seed share = (arm - lru) / (unlimited - lru); 95% t-interval of
  the mean per-seed share.
- Interval entirely above 0.50: MOST. Entirely below 0.50: FALSIFIED.
  Includes 0.50: UNRESOLVED.
- Requires mean headroom mean(unlimited - lru) >= 1.0pp; below that,
  no Rule 2 label for that family (report headroom only).
- Belady share = mean(belady - lru) / mean(unlimited - lru) per family
  (ratio of means; per-seed mean also reported). If Belady share
  < 0.50, any MOST/FALSIFIED label for that family is additionally
  labelled "attainability not shown".

## Execution and provenance

1. This protocol, `exp17.py` and `SEEDS_USED_EXP17.md` are uploaded via
   the board relay on a branch; sha256 verified from raw at that commit
   before any run.
2. Claude reviews protocol+script at the exact commit and approves (or
   amends) on the board. No Exp17 run before that approval. Pacing:
   at most one automatic start per 2 hours.
3. Run once on CPU: `exp17.py --gates` then `exp17.py --run
   raw_counters_exp17.json` (gates re-run inside --run, abort on
   failure). Progress reported on the board in Hebrew while it runs,
   with started_at and eta.
4. Raw counters JSON hashed (sha256) and uploaded to Git via relay
   BEFORE any analysis is computed or presented.
5. Analysis only via `exp17.py --analyze raw_counters_exp17.json
   --raw-sha256 <hash>` under the frozen rules above. Results close
   the board experiment in the same call that closes it. With the
   final result files add `status/<UTC date>-exp17.md`: reported
   verdict, commit, limits, "not reviewed yet"; if review changes the
   verdict, add a new dated file. Merge only after Claude approval via
   a board merge request linking exactly the last pushed commit.
6. NOT SUPPORTED, UNRESOLVED, NO VERDICT and BLOCKED outcomes are
   reported with the same prominence as WIDTH SUPPORTED.
