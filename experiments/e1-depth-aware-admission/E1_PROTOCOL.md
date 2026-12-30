# E1 Protocol — Depth-Aware Admission under Compute-Saved (FROZEN PENDING REVIEW)

Status: **protocol-development only.** Per ChatGPT Executive Directive
2026-12-30 (E1 Protocol Gate, P0), E1 is approved for protocol development
and review, **not for execution**. No simulation has been run under this
protocol. Execution requires explicit approval of this complete protocol.
Resource constraint: free local CPU / free Kaggle T4 only; no paid
infrastructure, no employer hardware.

Prior classifications are unchanged and are not reinterpreted by E1:
Aged LFU FAIL, Regime-Aware FAIL, Admission-First conclusive FAIL,
exploratory iter14/15 FAIL, prefetch-gating PASS in simulation only,
quantization pilot NOT YET TESTED. E1 is a new experiment on a new metric
and trace semantics, not a re-analysis of those results.

## 1. Two separate research questions and estimands

The audit's single "+2pp" gate conflated two questions. They are separated:

**Question A (metric validity of the one robust positive).** Does
admission/bypass retain its advantage over LRU when value is measured as
compute-saved (E1_METRIC_SPEC.md) on prefix-tree traces, rather than hit
rate on flat equal-cost blocks?
- Estimand ΔA = CSR(static admission-LRU) − CSR(LRU), paired on identical
  traces, pooled over held-out families (equal family weight).
- Reporting criterion (pre-registered): A is **supported** iff point
  estimate ΔA ≥ +1.0pp **and** lower bound of the 95% CI > 0.
  A is **refuted** iff upper bound of the 95% CI < +1.0pp.
  Otherwise A is **inconclusive**. The +1pp materiality floor is half the
  B gate because A asks whether an existing ~+6.5pp hit-rate effect
  survives a metric change at all, not whether a new mechanism wins.
- Secondary reporting: hit-rate Δ on the same traces, and the ratio
  ΔA / hit-rate Δ, so metric attenuation is quantified, not hidden.

**Question B (new mechanism).** Does depth-aware admission outperform the
strongest static admission policy under compute-saved?
- Estimand ΔB = CSR(depth-aware admission) − CSR(static admission-LRU),
  paired, pooled over held-out families (equal family weight). Static
  admission-LRU is pre-declared the strongest static comparator based on
  prior results; ARC is a secondary comparator, reported but not gated,
  to avoid post-hoc "best baseline" selection.
- Gate (pre-registered): B **passes** iff ΔB ≥ +2.0pp, lower bound of the
  95% CI > 0, **and** the per-family safety floor holds (no held-out
  family point estimate below −1.0pp). Any other outcome is B **FAIL**
  (with A reported independently; A-supported + B-FAIL is a coherent,
  publishable outcome: admission survives the metric, depth weighting
  adds nothing).

A and B are reported separately in all cases. No combined verdict.

## 2. Metric

Primary: compute-saved ratio (CSR), defined mathematically and
operationally in E1_METRIC_SPEC.md. Secondary: block hit rate (contiguous
prefix blocks / total path blocks), request full-hit rate, mean saved
depth, evictions, admissions/bypasses, per-depth CSR decomposition.
Hit rate is never a substitute primary endpoint.

## 3. Trace generator (summary; full spec in E1_METRIC_SPEC.md §5)

Synthetic prefix-tree traces: shared trunks, branching, one-hit prompts.
Block = 16 tokens; path length (depth) 4–64 blocks. Six held-out workload
families (parameter regimes), 8 seeds each = 48 trace replicates; the
replicate (family × seed) is the statistical unit. Development families
(disjoint parameters and disjoint node-ID space) may be used only for
implementation sanity checks before freeze; no tuning on held-out data,
no parameter selection from held-out results. Capacity, warm-up, drift,
and one-hit rules are frozen in the metric spec.

## 4. Policies / baselines (summary; validation in E1_BASELINE_VALIDATION.md)

LRU; static admission-LRU (frequency-sketch admission, cost-blind);
depth-aware admission (identical sketch and machinery, admission score
multiplied by block recompute cost w_d — the single manipulated factor);
ARC (secondary); MIN/Belady as a **non-optimal reference** for CSR
(proven in E1_BASELINE_VALIDATION.md), plus an optional ILP offline
optimum on subsampled traces as a certified bound where solvable.
Identical capacity in blocks, identical accounting, identical warm-up
exclusion for every policy.

## 5. Statistics (summary; E1_POWER_AND_STATISTICS.md)

Paired replicates; stratified cluster bootstrap over replicates
(10,000 resamples, fixed seed) for ΔA/ΔB CIs; per-family safety floor
−1.0pp (point estimate); power rationale and sensitivity table
pre-registered; stopping/failure rules below. No interim peeking at
held-out aggregates to alter design; a run either completes all 48
replicates or is reported as infrastructure-incomplete with no verdict.

## 6. Stopping and failure rules

- Implementation sanity checks on development families must pass
  (deterministic replay, accounting invariants in metric spec §6) before
  any held-out trace is generated. Failure there = infrastructure stop,
  fix, re-freeze hash; no scientific verdict.
- If B fails the gate: depth-aware admission as formulated is closed;
  no threshold, weight-function, or family-set revision on the same
  held-out data. A revised mechanism needs a new protocol and fresh
  held-out families/seeds.
- If A is refuted: the program's one robust positive does not survive
  the compute-saved metric; that result is reported as prominently as a
  pass and triggers thesis reassessment, not metric shopping.
- Sensitivity analyses (pre-registered, non-gating): w_d ∈ {1, d, 2d−1},
  capacity ∈ {0.5×, 1×, 2×} primary, one-hit fraction ±50% relative.
  Sensitivity results cannot overturn the primary verdict.

## 7. Reproducibility artifacts

Frozen before execution: this protocol + metric spec + baseline
validation + power doc (hashes recorded in DECISION_LOG at approval),
generator code with seed list, policy code, analysis script. Raw per-
replicate outputs (per policy: CSR, hit rate, counters) preserved;
headline numbers recomputed from raw by an independent script. All
artifacts committed to the Lab repository under the E1 directory.

## 8. Unresolved design decisions for review

1. w_d = d (linear attention-cost proxy) as primary vs 2d−1; sensitivity
   covers both, but primary choice is a judgment call.
2. A materiality floor +1.0pp (proposed) vs symmetric +2.0pp.
3. Whether ARC should be co-gating for B despite post-hoc-selection risk.
4. ILP offline optimum: include as certified bound on subsamples
   (extra implementation) or report MIN reference only.
5. Family parameter ranges: synthetic regimes are invented; external
   validity vs production traces remains the known weakness. A public
   trace family, if licensing/availability allows, would strengthen E1
   but is not assumed.
