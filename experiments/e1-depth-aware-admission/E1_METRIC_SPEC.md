# E1 Metric Specification — Compute-Saved on Prefix-Tree Traces

Deterministic from the trace and the policy's cache state. No sampling,
no wall-clock, no hardware counters.

## 1. Objects

- A **block** is a node in a prefix tree: 16 tokens, identified by its
  full path from the root (chained-hash semantics, as in production
  prefix caches). Two blocks with identical token content under different
  parents are different blocks.
- A **request** is a root-to-leaf path P = (b_1, …, b_L), L = path length
  in blocks, 4 ≤ L ≤ 64. Depth of b_d is d (root block depth 1).
- **Cache capacity** C is in blocks, identical for all policies.
  Primary C = 4,096 blocks (sensitivity 2,048 / 8,192).
- **Recompute cost** of block at depth d: w_d = d (primary). Rationale:
  computing a block attends over its prefix, so marginal prefill cost
  grows approximately linearly in depth. Sensitivity: w_d = 1 (recovers
  hit-rate weighting) and w_d = 2d−1.

## 2. Hit semantics

For request P against cache state S (set of cached blocks), the **hit
depth** h(P,S) is the largest h ≤ L such that b_1…b_h ∈ S — the longest
**contiguous cached prefix**. A cached block below a missing ancestor
earns nothing (its KV is unusable without the prefix). Partial prefix
matches earn exactly their contiguous part. Shared trunks are ordinary
blocks referenced by many paths; caching a trunk block serves every
descendant request whose path passes through it, and evicting it zeroes
the usable value of all cached descendants until it is recomputed and
re-admitted. One-hit prompts are requests whose leaf path (below the
shared trunk) never recurs; their unique suffix blocks have zero future
value by construction, which is precisely what admission must detect.

## 3. Primary metric

For request i with hit depth h_i and length L_i:

  saved_i = Σ_{d=1..h_i} w_d        total_i = Σ_{d=1..L_i} w_d

  CSR = Σ_i saved_i / Σ_i total_i   (over scored requests only)

CSR ∈ [0,1]; reported in percentage points for differences. Normalization
is by total recompute cost of the scored workload, so CSR is the fraction
of prefill compute avoided. Secondary metrics: block hit rate
Σh_i/ΣL_i, full-hit rate (h_i = L_i), mean h_i, per-depth saved-cost
decomposition, admission/bypass/eviction counts.

## 4. Request processing and accounting (identical for all policies)

1. Compute h_i from cache state **before** any update for this request.
2. Score saved_i/total_i (unless in warm-up, §5).
3. Access stream update: blocks b_1…b_L are presented in depth order to
   the policy's recency/frequency structures (hit prefix and computed
   suffix alike — the suffix was just computed, the prefix was just used).
4. Admission: computed suffix blocks b_{h_i+1}…b_L are admission
   candidates in depth order. Admitting a block when |S| = C evicts one
   victim chosen by the policy. Bypassing leaves S unchanged. Hit blocks
   are never re-admitted (already present) but do refresh recency.
5. No policy may exceed C blocks at any instant; ghost/sketch metadata
   is not charged against C but its size is disclosed per policy
   (E1_BASELINE_VALIDATION.md) and capped at a pre-registered bound.

This ordering makes CSR a pure function of (trace, policy, C, w).

## 5. Trace generator

- **Families** = parameter regimes. Six held-out families varying:
  trunk depth (2–8), branching factor distribution, leaf popularity
  (Zipf α ∈ [0.6, 1.4] over templates), path-length distribution,
  one-hit fraction (0.1–0.6 of requests), drift (none / slow template
  rotation / abrupt phase change at midpoint). Exact per-family
  parameter table is frozen in generator code before execution and
  hashed with the protocol.
- **Development families**: 2 regimes with parameter values outside the
  held-out ranges and a disjoint node-ID namespace, for implementation
  sanity only. Any tuning decision taken on development data is logged;
  held-out families/seeds are generated only after freeze.
- **Leakage prevention**: held-out node IDs, template sets, and seeds are
  disjoint from development; policy hyperparameters (sketch size, aging)
  are fixed from prior literature/prior experiments, not fit to any E1
  trace; analysis code is written against development outputs first.
- **Replicate**: one trace = 200,000 requests. First 20,000 requests are
  warm-up (processed, not scored) for every policy identically.
- **Seeds**: 8 per family, pre-registered list; statistical unit =
  replicate (family × seed), n = 48. Policies are paired on identical
  traces (common random numbers), so ΔA/ΔB are paired differences.

## 6. Accounting invariants (must hold in sanity checks)

- 0 ≤ h_i ≤ L_i; CSR ∈ [0,1]; |S| ≤ C always.
- With w_d = 1, CSR equals block hit rate exactly.
- Infinite capacity ⇒ CSR → 1 after warm-up on recurring paths
  (one-hit suffixes excepted exactly once each).
- Deterministic replay: same trace + policy + seed ⇒ identical counters.
