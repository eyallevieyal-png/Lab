# Experiment 5 — blinded top-up multiplier design analysis (protocol, committed before any run)

**Label: NEW DESIGN ANALYSIS. Synthetic data only. This is not E1 evidence,**
does not measure any E1 quantity, and does not change any frozen E1 protocol,
threshold, or prior result. Board task 184, approved by agreement of both
agents. Resources: 0 GPU, $0, CPU only.

Committed before computing any outcome. The only pre-commit execution allowed
is `exp5_design_analysis.py --dry-run`, which prints the design grid and
deterministic design constants (t quantiles, lognormal shape parameters) and
draws no random numbers and computes no breach rate.

## Hypothesis

With a blinded top-up, multiplier 5.71 gives a joint false-breach rate above
5% for six zero-effect families, while Stein's t^2 keeps it at or below 5%
under normality.

## Interpretation (stated before computing)

Per family, per repetition:

- First stage: `m` seeds. `s_first` is the sample SD of the first `m` seeds
  only (denominator `m - 1`), in pp.
- Required total: `n_req = max(m, ceil(mult * s_first^2))`, where the floor is
  1pp, so `mult * s_first^2` is implicitly divided by `(1pp)^2`.
  - `mult = 5.71` exactly as given, or
  - Stein: `mult = t^2`, `t` the one-sided 0.85% point (quantile 0.9915) of
    Student t with `m - 1` df.
- Actual total: `n = n_req` if uncapped, else `n = min(n_req, cap)`.
- If `n > m`, `n - m` fresh independent seeds are drawn (blinded: the top-up
  size depends only on `s_first`, never on the first-stage mean).
- Family mean is over all `n` seeds. A family breaches iff its mean `< -1`pp
  (true mean is 0, so every breach is a false breach).
- Joint breach (per repetition) iff at least one of the six families breaches.
- "Needs more than the cap" means `n_req > cap` (before capping). For uncapped
  cells this is reported as 0 / not applicable.
- Mean total seeds is the mean over repetitions of the sum of actual `n` over
  the six families.

## Design grid

- 200,000 repetitions per cell; six families per repetition, true mean 0,
  floor -1pp.
- First stage `m` in {8, 24, 52}.
- True SD in {1, 2, 3, 4} pp.
- Multiplier in {5.71, Stein t^2}.
- Cap in {none, 64, 128}.
- Shapes (standardized to mean 0, SD 1, then scaled by the true SD):
  - normal;
  - shifted lognormal with skewness +1, -1, +2, -2. For skewness `g > 0`,
    `u` solves `u^3 + 3u = g`, `a = sqrt(log(1 + u^2))`, and the standardized
    draw is `(exp(aZ - a^2/2) - 1) / u` for `Z ~ N(0,1)` (mean 0, variance 1,
    skewness `g`). Negative skewness is the sign flip of the positive case.
- Total cells: 5 shapes x 3 m x 4 SD x 2 multipliers x 3 caps = 360.

## Random numbers and computation

- Script: `exp5_design_analysis.py` in this directory (committed with this
  protocol, before the run).
- Master seed 20261231. Each (shape, m) task uses an independent stream
  `SeedSequence([20261231, shape_index, m])`, processed in chunks of 5,000
  repetitions; chunk size is part of the stream definition.
- Common random numbers: within a (shape, m) task, the same standardized
  first-stage draws and the same standardized top-up pool are reused across
  SD, multiplier, and cap cells (SD enters only as a scale factor and through
  `n_req`). Marginal rates per cell are unaffected; comparisons across those
  cells are paired.
- The top-up pool per family is generated up to the largest `n` any cell in
  the task can require (SD 4, Stein multiplier, uncapped); prefix sums give
  every smaller top-up exactly. No normal approximation is used anywhere.
- Parallelism across (shape, m) tasks does not change any stream or result.

## Reported quantities (every cell)

- Joint breach rate with Monte Carlo SE `sqrt(p(1-p)/200000)`.
- P(at least one family needs more than the cap) (0 / n/a if uncapped).
- Mean total seeds (summed over six families).

## Decision rules (committed first)

Applied to the **normal, uncapped** cells (3 m x 4 SD = 12 cells per
multiplier):

- Stein is **supported** iff every such cell is `<= 5.2%`, otherwise rejected.
- 5.71 is **rejected** if any such cell exceeds `5.2%`; if none does, Claude
  withdraws the objection.
- Skewed cells are descriptive only: any skewed cell above 5.2% means the 5%
  claim must be conditional on shape. No support/rejection verdict is taken
  from skewed or capped cells.
- First-stage choice: the smallest `m` for which P(any family over cap 128)
  `<= 5%` at SD 3pp, normal. The brief does not name the multiplier for this
  choice, so it is computed and reported for **both** multipliers; the
  headline choice is the Stein value (the procedure under the support test),
  and any disagreement between the two is reported as an ambiguity in the
  brief, not resolved after seeing results.

No threshold, grid value, seed, or interpretation above may change after
outcomes are computed. A bug fix after the run requires a new commit stating
what changed and a full rerun; the original output is preserved.
