# E1 Baseline Validation — Fairness and the Belady Question

## 1. Policies, one manipulated factor

All policies share: capacity C blocks, request processing and accounting
(E1_METRIC_SPEC.md §4), warm-up exclusion, trace pairing.

- **LRU**: admit every computed block; evict least-recently-used.
  No metadata beyond recency order.
- **Static admission-LRU** (pre-declared strongest static comparator;
  the policy family behind the prior +6.5pp hit-rate result):
  frequency sketch (count-min, 4×C counters, periodic halving every
  10·C accesses — parameters fixed a priori, disclosed, not tuned on E1
  data). Candidate admitted iff sketch count(candidate) >
  sketch count(victim), victim = LRU block; ties bypass. Cost-blind:
  depth plays no role. This is Question A's treatment and Question B's
  comparator.
- **Depth-aware admission** (Question B treatment): identical sketch,
  identical victim rule, identical everything except admission score =
  count × w_d. Candidate admitted iff count(cand)·w_{d(cand)} >
  count(victim)·w_{d(victim)}. The single manipulated factor is depth
  weighting, so ΔB attributes cleanly.
- **ARC** (secondary comparator, not gated): standard ARC adapted to the
  block access stream of metric spec §4 step 3; ghost lists capped at C
  entries each, disclosed. Reported for context against the literature
  baseline; excluding it from the gate avoids post-hoc best-baseline
  selection. Review may promote it to co-gating (unresolved decision 3).
- **MIN / Belady** (reference only, §2) and optional ILP optimum (§3).

Metadata fairness: sketch/ghost memory is not charged against C (standard
in the caching literature) but sizes are disclosed and bounded a priori;
no policy receives future information except the explicitly offline
references.

## 2. Belady/MIN is NOT optimal under E1 semantics — counterexample

Classical Belady (evict farthest-next-use) is optimal for equal-size,
equal-cost demand paging minimizing miss count. E1 violates both
premises: block value w_d varies with depth, and value is contiguous-
prefix-dependent. MIN therefore does **not** bound CSR.

Counterexample (weighted value alone suffices). Capacity C = 2 blocks.
Blocks A (w=100), B (w=1), C' (w=1). Request sequence (single-block
paths for clarity): A, B, C', then (B, C') repeated 10 times, then A.
- MIN: at C' arrival, A's next use is farthest, so MIN evicts A. It then
  hits all 20 B/C' requests and misses final A. Saved = 20, misses = 2
  (initial A/B aside, counting steady state).
- Optimal for CSR: keep A and B, bypass C' every time. Hits: B ×10 and
  final A. Saved = 10 + 100 = 110, with 10 misses.
MIN minimizes misses and is catastrophically worse on compute-saved
(20 vs 110). Hence any "gap to Belady" reported under CSR would be
meaningless or negative. MIN is retained only as a labeled
**non-optimal miss-count reference**; it must never be called a bound,
ceiling, or oracle for CSR in E1 reporting.

Prefix contiguity breaks MIN further: a deep block's value is zero while
an ancestor is absent, so next-use distance of the block alone does not
determine its value even at equal w.

## 3. Correct offline reference

The true offline optimum is weighted prefix caching: choose cache states
over time to maximize Σ saved_i subject to |S_t| ≤ C and contiguity
semantics. This is an integer optimization (NP-hard in general weighted
caching); no polynomial Belady-like rule exists. Options, pre-registered:
(a) report no offline bound, only paired policy differences (sufficient
for ΔA/ΔB, which are the estimands); (b) additionally solve an ILP on
subsampled traces (e.g., 5,000 requests, reduced capacity) and report
the certified optimum or LP-relaxation upper bound for those subsamples
only, labeled as such. Option (b) is unresolved decision 4; it is
context, never a gate.

## 4. Fairness checks before execution

- Identical C, warm-up, accounting order verified by invariant tests
  (metric spec §6) on development families for every policy.
- Sketch parameters and ARC caps frozen in code hash; any change after
  held-out generation invalidates the run.
- Paired traces: every policy sees byte-identical request streams.
