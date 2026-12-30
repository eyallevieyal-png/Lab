# E1 Power and Statistics (pre-registered)

No E1 data exists. All numbers below are design assumptions, stated so
review can challenge them before execution — not results.

## 1. Unit, pairing, estimands

Statistical unit = trace replicate (family × seed), n = 48
(6 held-out families × 8 seeds). Policies paired on identical traces.
ΔA and ΔB are means of per-replicate paired CSR differences, pooled with
equal family weight (mean of family means), so a large-effect family
cannot dominate by construction. Per-family ΔA/ΔB always reported.

## 2. Inference

95% CI by stratified cluster bootstrap: resample replicates with
replacement within each family, recompute pooled Δ, 10,000 resamples,
fixed bootstrap seed recorded in analysis code; percentile interval.
No normal-approximation CI as primary (paired differences may be
skewed by drift families). Multiplicity: A and B are separate questions
with separate criteria (E1_PROTOCOL.md §1); no joint claim is made, so
no correction is applied, and neither verdict may be borrowed to soften
the other.

## 3. Power rationale

Paired-difference SD across replicates is unknown before data; design
assumes σ_Δ ∈ {1, 2, 3}pp (prior flat-cache sims showed paired policy
differences far less variable than raw hit rates, but prefix semantics
may widen this — hence the pessimistic column).

Detectable effect at n=48, two-sided α=0.05, power 0.80
(δ ≈ 2.8·σ_Δ/√48 ≈ 0.40·σ_Δ):
- σ_Δ = 1pp → δ ≈ 0.4pp
- σ_Δ = 2pp → δ ≈ 0.8pp
- σ_Δ = 3pp → δ ≈ 1.2pp

Both gates (+1pp materiality for A, +2pp for B) are therefore powered
under all three assumptions at the pooled level, provided true effects
are at gate size. Per-family (n=8): δ ≈ 1.0·σ_Δ, so per-family results
are safety/descriptive only — the −1pp floor is a point-estimate guard
against a family-level regression, not a powered per-family test, and
will be described that way. If realized σ_Δ > 5pp, pooled δ ≈ 2pp and
B becomes marginal; that outcome is reported as underpowered-inconclusive
for B rather than re-powered post hoc on the same data.

## 4. Stopping, failure, sensitivity

- No interim analysis of held-out aggregates; all 48 replicates or
  infrastructure-incomplete with no verdict.
- Sanity/invariant failure on development families stops before held-out
  generation (infrastructure, not science).
- B gate failure closes depth-aware admission as formulated; A refutation
  triggers thesis reassessment. No threshold/weight/family revision on
  the same held-out data (E1_PROTOCOL.md §6).
- Pre-registered non-gating sensitivities: w_d ∈ {1, d, 2d−1};
  C ∈ {2,048, 4,096, 8,192}; one-hit fraction ×{0.5, 1, 1.5} relative.
  Reported in full, cannot overturn primary verdicts.
- Compute estimate: 48 replicates × 200k requests × ~5 policies,
  pure CPU simulation, well within local CPU / free T4 session limits;
  no GPU required. Exact runtime measured on development families
  before approval is requested for execution.

## 5. Reproducibility

Seed list, generator parameters, policy code, and analysis script frozen
and hashed at approval; raw per-replicate counters preserved; headline
ΔA/ΔB recomputed from raw by independent script; bootstrap seed fixed.
