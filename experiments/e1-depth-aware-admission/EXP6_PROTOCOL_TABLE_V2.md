# Experiment 6 — E1 generator/simulator infrastructure check, table v2

Status: committed before the Experiment 6 run. Infrastructure check only.
No policy comparison is interpreted, no policy-difference estimand is
computed or printed, and no held-out trace is generated. Metric definitions
are from `E1_METRIC_SPEC.md` (present at Lab commit 17f03b8, unchanged on
main bfa541d at authoring time). Policies are as defined in
`E1_BASELINE_VALIDATION.md`. Budget: 0 GPU hours, $0, local CPU only.

## Provenance of table v2 (read first)

No "table v2" existed in the Lab repository at main bfa541d (code search
for the phrase returned no items; the E1 directory held only the protocol,
metric spec, baseline validation, power doc and amendment). The only exact
parameter table anywhere was the PROPOSED, unfrozen table from Board task
56 (H1-H6 / D1-D2 trunk, branching, Zipf alpha, path length, one-hit,
drift). This file therefore authors table v2 explicitly: it adopts the
proposed table's values unchanged and adds the operational parameters the
proposed table lacked (template count, branch-group construction, rotation
schedule, seed list, node-ID namespaces, expected-value definitions).
Table v2 as written here is the frozen input for Experiment 6
infrastructure purposes. It does not by itself authorize held-out E1
execution; that still requires the complete E1 protocol to be agreed and
recorded before any held-out trace exists.

## Table v2

Path length = blocks per request, drawn per template (and per one-hit
request) from the stated distribution, rounded to nearest integer, clipped
to [max(4, trunk+1), 64]. Branching mean b: Poisson mean, or 1/p for
Geometric(p). Templates T = recurring template paths per family.
Branch groups G = ceil(T / b): templates are assigned to G groups in
contiguous popularity order; templates in a group share the branch node at
depth trunk+1, and share only the trunk above it; suffix nodes below the
branch node are unique per template. Popularity: Zipf over template slots,
weight proportional to (rank)^(-alpha), rank 1 = most popular, fixed per
slot across replacement. One-hit: with probability p_one a request is
one-hit: shared trunk plus a unique suffix that never recurs; its length is
drawn from the same path-length distribution. Drift / rotation: the trace
is 20 epochs of 10,000 requests. "slow rotation" replaces ceil(0.05*T)
template slots at the start of each epoch after the first, in rotating
slot order, with freshly drawn templates (new suffix node IDs, new length;
slot popularity and branch group inherited). "abrupt" replaces the
even-indexed half of the slots once, at the midpoint epoch (epoch 10).
"none" replaces nothing. Replacement templates are all drawn up front from
the template RNG stream, so the full schedule is known before requests are
drawn. A rotation-rate-zero run sets every replacement count to zero.

Held-out families (listed for analytic W/C only; no held-out trace is
generated in Experiment 6):

| family | trunk | branching | alpha | path length | one-hit | drift | T |
|---|---|---|---|---|---|---|---|
| H1 | 2 | Poisson(3) | 0.6 | Normal(16, 4) | 0.10 | none | 512 |
| H2 | 3 | Poisson(5) | 0.8 | Normal(24, 6) | 0.25 | slow rotation | 384 |
| H3 | 4 | Geometric(p=0.25) | 1.0 | LogNormal(mu=3.2, sigma=0.4) | 0.40 | abrupt at midpoint | 320 |
| H4 | 5 | Poisson(8) | 1.1 | Normal(32, 8) | 0.30 | none | 256 |
| H5 | 6 | Geometric(p=0.15) | 1.25 | LogNormal(mu=3.5, sigma=0.5) | 0.50 | slow rotation | 224 |
| H6 | 8 | Poisson(12) | 1.4 | Normal(44, 10) | 0.60 | abrupt at midpoint | 192 |

Development families (the only families run in Experiment 6; every numeric
parameter outside the held-out span, as in the proposed table):

| family | trunk | branching | alpha | path length | one-hit | drift | T |
|---|---|---|---|---|---|---|---|
| D1 | 1 | Poisson(1.5) | 0.4 | Normal(10, 3) | 0.05 | none | 256 |
| D2 | 10 | Poisson(16) | 1.6 | Normal(52, 6) | 0.75 | abrupt at midpoint | 192 |

Analytic working set W (recurring blocks only; one-hit suffixes are
unbounded by construction and excluded): W = trunk + G +
T * E[max(L - trunk - 1, 0)], with the expectation over the exact
rounded/clipped path-length distribution. W/C uses C = 4,096.

## Node-ID namespaces (disjoint by construction)

Block ID = (namespace << 60) | (unique << 7) | depth, depth in [1, 64].
Development namespace = 1, held-out namespace = 2 (reserved; no held-out
ID is generated in Experiment 6). The namespace bit field makes the two ID
ranges disjoint by construction. Within a development family, unique IDs
are allocated in disjoint ranges: trunk, branch groups, template suffixes
(sequential counter, asserted below 10,000,000), and one-hit suffixes
(starting at 10,000,000, stride 64 per one-hit request).

## Run definition

- Families D1 and D2, seeds D1 = [1101, 1102], D2 = [2101, 2102],
  200,000 requests per trace, first 20,000 warm-up (processed, not scored),
  C = 4,096 blocks, primary weight w_d = d, plus w_d = 1 accounting.
- Policies (all frozen policies from E1_BASELINE_VALIDATION.md): LRU;
  static admission-LRU (count-min sketch, 4 rows x C counters, halving
  applied at the first request boundary after every 10*C accesses, admit
  iff sketch(candidate) > sketch(LRU victim), ties bypass);
  depth-aware admission (identical, score = count * w_d); ARC (standard
  ARC on the block access stream, ghost lists capped at C each);
  MIN/Belady as a labeled non-optimal miss-count reference only (demand
  loading on the access stream, evict farthest next use; never a bound or
  ceiling for CSR).
- Accounting order per E1_METRIC_SPEC.md section 4: hit depth from cache
  state before update; score unless warm-up; access-stream update in depth
  order; admission candidates are the computed suffix blocks in depth
  order; a suffix block already cached is refreshed, never re-admitted.
- Plus, per trace: an unlimited-capacity run (admit-all; hit depth checked
  against the longest previously seen prefix, computed independently from
  first-occurrence positions in the flattened access stream; one-hit
  suffix blocks, unique by construction and never recurring, are counted
  in the distinct-block total but not retained in the membership set,
  which cannot change any future hit depth) and a rotation-rate-zero
  generation (template set checked unchanged).
- Replay: each trace is generated a second time from its seed and all
  policies rerun; trace hash and all counters must be identical.
- Generator: numpy PCG64, separate template and request RNG streams
  spawned from the trace seed; numpy version recorded in the results.

## Pass/fail rule (all must hold; any failure: stop, fix, commit a new
version, rerun)

1. Replay gives an identical trace hash and identical counters.
2. Metric-spec section 6 bounds hold (0 <= h <= L, CSR in [0,1],
   |S| <= C), and with w = 1 CSR equals block hit rate exactly
   (integer cross-multiplication).
3. With unlimited capacity, every request's hit depth equals its longest
   previously seen prefix.
4. No request breaks 4 <= L <= 64 or L >= trunk depth + 1.
5. Realised one-hit fraction within 1pp of target.
6. Realised mean path length within 0.5 block of the expected value from
   the drawn template table, popularity and drift schedule:
   mean over epochs of [(1 - p_one) * sum_slot q_slot * L_slot(epoch)
   + p_one * E[L_one-hit]], E[L_one-hit] analytic over the exact
   rounded/clipped distribution.
7. Rotation rate zero leaves the template set unchanged.
8. Development and held-out node-ID namespaces are disjoint by
   construction (namespace bit field; asserted on generated IDs).

Report: runtime per trace, analytic W/C for H1-H6, per-policy counters
without interpretation, trace hashes, and the eight checks per trace.
Implementation: `exp6_generator_simulator.py` in this directory, committed
with this file before the run; results committed to the same branch after
the run.
