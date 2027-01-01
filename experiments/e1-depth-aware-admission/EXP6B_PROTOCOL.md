# Experiment 8 (hypothesis 6b) — E1 simulator correctness: slow drift, LogNormal lengths, replacement sketch

Status: committed before the Experiment 8 run, together with the code.
Protocol and script only; no Experiment 8 result exists at this commit.

Simulator-correctness check only. No policy comparison is interpreted,
no policy-difference estimand and no CSR comparison is computed or
printed, and no held-out trace is generated. Metric definitions are from
`E1_METRIC_SPEC.md`; policies are as defined in
`E1_BASELINE_VALIDATION.md`, with the count-min sketch hash replaced as
specified below. Budget: 0 GPU hours, $0, local CPU only.

## Why this experiment exists

Experiment 6 (`EXP6_PROTOCOL_TABLE_V2.md`, PR #7) exercised the E1
generator/simulator on development families D1 (no drift, Normal
lengths) and D2 (abrupt drift, Normal lengths). It did not exercise
slow drift, LogNormal path lengths, or the sketch's row independence,
and its sketch hash derived all four rows from two 32-bit multipliers
applied to `block_id >> 7`. Experiment 8 adds one new development
family, D3, that exercises exactly those three things, replaces the
sketch hash, and checks the simulator against a separate simple
implementation on small streams. A PASS would support only the claim
"the simulator implements slow drift, LogNormal lengths and the new
sketch as specified, on development data". It would not support any
claim about policy quality, and it does not authorize held-out E1
execution.

## Development family D3

Every numeric parameter is outside the held-out span of table v2
(trunk 2-8, branching mean up to 12, alpha 0.6-1.4, LogNormal mu
3.2/3.5, one-hit 0.10-0.60), as with D1/D2:

| family | trunk | branching | alpha | path length | one-hit | drift | T |
|---|---|---|---|---|---|---|---|
| D3 | 9 | Poisson(14) | 0.5 | LogNormal(mu=3.7, sigma=0.3) | 0.65 | slow, formula below | 208 |

Branching enters only through its mean, as in Experiment 6: branch
groups G = ceil(T / 14) = ceil(208 / 14) = 15. Templates are assigned
to groups in contiguous popularity order
(`group = min(G-1, slot * G // T)`); templates in a group share the
branch node at depth trunk+1 = 10 and the trunk above it; suffix nodes
below the branch node are unique per template. Popularity is Zipf over
template slots, weight proportional to rank^(-0.5), fixed per slot
across replacement. Path length is drawn per template (and per one-hit
request) from LogNormal(3.7, 0.3), rounded to nearest integer, clipped
to [max(4, trunk+1), 64] = [10, 64]. With probability 0.65 a request
is one-hit: shared trunk plus a unique suffix that never recurs, its
length drawn from the same distribution. Node-ID namespaces and
allocation ranges are exactly as in Experiment 6 (development
namespace 1; held-out namespace 2 reserved and never generated;
template suffix unique IDs below 10,000,000; one-hit suffix unique IDs
from 10,000,000 with stride 64 per one-hit request).

Analytic working set (recurring blocks only, as in Experiment 6):
W = trunk + G + T * E[max(L - trunk - 1, 0)] over the exact
rounded/clipped length distribution. For D3 this gives
E[L] = 41.715383, W = 6620.800, and with C = 4,096:

  W / C = 1.616406 > 1.5

This is confirmed analytically before the run: the script recomputes
W/C as its first step and aborts before generating any trace if
W/C <= 1.5 (`--analytic-only` runs only this confirmation).

## Slow drift (the mechanism under test)

The trace is 20 epochs of 10,000 requests (epoch indices 0..19; the
first 20,000 requests, epochs 0-1, are warm-up: processed, not
scored). At the start of each epoch e = 2..19, every template slot s
with

  s mod 20 = (7 * (e - 2) + 3) mod 20

is replaced by a freshly drawn template: new suffix node IDs and a new
drawn length; slot popularity rank and branch group are inherited.
Epochs 0 and 1 replace nothing. Because 7 is coprime to 20, the 18
residues for e = 2..19 are distinct, so no slot is replaced twice;
residues 9 and 16 never occur. Replacement counts per epoch are 10 or
11 slots (T = 208), 188 replacements in total. All templates (initial
plus replacements) are drawn up front from the template RNG stream in
epoch-ascending, slot-ascending order, as in Experiment 6, so the full
schedule is known before requests are drawn.

## Replacement sketch

Both admission policies use a count-min sketch of 4 rows x C counters,
halving applied at the first request boundary after every 10*C
accesses, admit iff sketch(candidate) > sketch(LRU victim), ties
bypass; depth-aware admission multiplies both counts by w_d = d, as
before. Only the hash changes. Each row r = 0..3 has its own seed and
uses a 64-bit mixing hash of the full block ID (namespace, unique
field and depth all included):

  z = (block_id XOR seed_r) mod 2^64
  z = (z * 0xBF58476D1CE4E5B9) mod 2^64;  z = z XOR (z >> 29)
  z = (z * 0x94D049BB133111EB) mod 2^64;  z = z XOR (z >> 32)
  bucket = top log2(C) bits of z

Seeds, in row order: 0x9E3779B97F4A7C15, 0xC2B2AE3D27D4EB4F,
0x165667B19E3779F9, 0x85EBCA77C2B2AE63. These constants are arbitrary
and fixed a priori in this protocol; they were not fit to any trace.
The Experiment 6 hash is retained in the code only for the D2 shadow
report below; it never affects a cache in Experiment 8.

## Run definition

- D3, seeds 3101 and 3102, 200,000 requests per trace, first 20,000
  warm-up, C = 4,096, primary weight w_d = d plus w_d = 1 accounting.
  Policies: LRU; static admission-LRU; depth-aware admission; ARC
  (ghost lists capped at C each); MIN/Belady as a labeled non-optimal
  miss-count reference only; unlimited capacity. Accounting order per
  `E1_METRIC_SPEC.md` section 4, identical to Experiment 6. Each D3
  trace is also generated a second time from its seed and all policies
  rerun (replay).
- Check 3 uses 65,536 distinct real block IDs from the D3 seed-3101
  trace: recurring blocks in first-appearance order followed by
  one-hit suffix blocks in request order, selected at evenly spaced
  indices over that combined ordered pool. This includes late one-hit
  blocks whose unique field exceeds 2^24; the selected composition
  (recurring / one-hit / one-hit above 2^24) is reported.
- Checks 4 and 5 use the first 2,000 requests of D1 seed 1101, D2
  seed 2101 and D3 seed 3101 (all requests scored in these small
  streams; trace hashes reported to pin the streams).
- Generator: numpy PCG64, separate template and request RNG streams
  spawned from the trace seed, draw order as in Experiment 6; numpy
  and Python versions recorded in the results.
- Expected runtime is of order 10-20 minutes of local CPU (estimate
  from Experiment 6 timings; the measured runtime is reported). 0 GPU,
  $0.

## Pass/fail rule (all of checks 1-7 must hold; any failure: stop, fix, commit a new version, rerun — thresholds, seeds and parameters do not move)

1. Experiment 6 checks 1-6 hold on D3, both seeds: (1) replay gives an
   identical trace hash and identical counters; (2) metric-spec
   section 6 bounds hold (0 <= h <= L, CSR in [0,1], |S| <= C) and
   w = 1 accounting is exact; (3) with unlimited capacity, every
   request's hit depth equals its longest previously seen prefix,
   computed independently from first-occurrence positions; (4) no
   request breaks 4 <= L <= 64 or L >= trunk + 1; (5) realised
   one-hit fraction within 1pp of 0.65; (6) realised mean path length
   within 0.5 block of the expected value from the drawn template
   table, popularity and drift schedule (Experiment 6 definition).
2. Slow drift is exactly as specified, both D3 seeds: the set of
   slots whose template changes at each epoch e = 1..19 equals the
   formula set (empty for e = 1); no slot is replaced more than once;
   for a replaced slot only the suffix node IDs and the length may
   change (trunk and branch node identical to the slot's previous
   template, new suffix IDs disjoint from the old and from every
   previously used suffix ID); every slot's branch node is constant
   across all 20 epochs and the number of branch groups stays 15.
3. Sketch row independence on the 65,536 real IDs above: for every
   ordered row pair (a, b), a != b (12 pairs), the share of row-a
   colliding ID pairs that also collide in row b lies within
   0.5x-2x of 1/4096. The selected IDs are distinct and include
   one-hit blocks with unique field above 2^24 (count reported).
4. With halving off, the sketch estimate is never below the exact
   count: feeding each 2,000-request D1/D2/D3 stream into a fresh
   4 x 4096 sketch with halving disabled, min-row estimate >= exact
   count for every distinct block in the stream.
5. The primary simulator matches a separate simple (naive list-based)
   implementation exactly: for LRU, both admission policies and ARC,
   on the D1/D2/D3 2,000-request streams at C = 16 and C = 64, hit
   depth is identical on every request and all counters are exactly
   equal. The simple implementation shares only the protocol constants
   (hash seeds/multipliers, halving rule) with the primary code.
6. One-hit last-block recurrence within 1pp of zero, both D3 seeds:
   the share of one-hit requests whose last block appears in any later
   request is <= 0.01.
7. w = 1 CSR by general weight equals the separately counted hit
   blocks: the general-weight accumulator (prefix-sum table for
   w_d = 1) equals the separately accumulated hit-block count, exact
   integer equality, for every policy including unlimited, both D3
   seeds. (Equivalently w = 1 CSR equals block hit rate exactly.)

## Report only (no threshold; neither item can pass or fail the experiment)

- Orphan share per policy, both D3 seeds: at each epoch end (every
  10,000 requests, 20 snapshots), the share of cached blocks whose
  parent block is not cached, for LRU, both admission policies, ARC
  and the Belady reference; snapshots, mean, final, minimum and
  maximum reported. Unlimited capacity is excluded (its orphan share
  is zero by construction).
- D2 seed 2101 admission decisions, old vs new sketch: static
  admission-LRU at C = 4,096 over the full 200,000-request D2 trace
  runs with the new sketch deciding; the Experiment 6 sketch is
  updated in shadow on the same access stream with the same halving
  schedule, and at every admission decision (cache full, candidate not
  already present) its would-be decision against the same candidate
  and victim is recorded. Reported: decision count, new admit/bypass,
  old would-admit/would-bypass, and the count and share of decisions
  that differ. No CSR is reported for this run.

Report additionally: runtime per trace and total, analytic W/C for D3,
trace hashes, per-policy counters without interpretation, and checks
1-7 per trace / stream as applicable. No CSR difference between
policies is computed.

## Commands and files

Analytic confirmation only (no trace generated):

  python3 experiments/e1-depth-aware-admission/exp6b_generator_simulator.py --analytic-only

Tiny synthetic smoke test (no D1/D2/D3 trace, no result computed):

  python3 experiments/e1-depth-aware-admission/exp6b_generator_simulator.py --smoke

Full run (only after this protocol and the script are committed):

  python3 experiments/e1-depth-aware-admission/exp6b_generator_simulator.py experiments/e1-depth-aware-admission/exp6b_results.json

Implementation: `exp6b_generator_simulator.py` in this directory,
committed with this file before the run. Results
(`exp6b_results.json` and `EXP6B_RESULTS.md`) are committed to the
same branch after the run. Merge only on Board approval.
