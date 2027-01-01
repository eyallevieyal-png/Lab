# Experiment 9 (Exp5b) — floor-rule skew tolerance (protocol, committed before any run)

**Label: NEW SYNTHETIC DESIGN ANALYSIS (Exp5b). Synthetic data only. This is
not E1 evidence**, does not measure any E1 quantity, and does not change any
frozen E1 protocol, threshold, or prior result. Resources: 0 GPU, $0, CPU only.

Committed before computing any outcome. The only pre-run executions allowed
are `exp5b_floor_rule.py --dry-run` (design grid and deterministic constants;
no random draws, no rates) and `exp5b_floor_rule.py --smoke` (deterministic
unit checks on hand-computed examples; no random draws, no rates). No result,
rate, or detection number from this design exists at commit time.

## Question and hypothesis

Exp5 (PR #6, merged at main `2b0be567afe77b951c8323aae926adb89c6e55f5`;
protocol+script committed before its run at
`2af2d684b33f6308cbb9291e1881e382175a339c`) found the Stein top-up rule keeps
the six-family joint false-breach rate at or below 5.2% under normality, but
positive skewness breaks it somewhere between 0 and +1, exact level unknown.

- **H(a):** rule (a) below exceeds 5.2% joint false breach at skewness 0.25
  (maximum over the uncapped `m` x SD cells at that skewness).
- Rules (b) and (c) may tolerate skewness 0.5 (tolerance defined below).
  This is what the run measures; it is not assumed.

## Stein definition inherited from Exp5 (exact)

Per family, per repetition, exactly as in Exp5 / PR #6:

- First stage: `m` seeds. `s_first` is the sample SD of the first `m` seeds
  only (denominator `m - 1`), in pp.
- Required total: `n_req = max(m, ceil(mult * s_first^2))`, floor 1pp, so
  `mult * s_first^2` is implicitly divided by `(1pp)^2`.
- Actual total: `n = n_req` if uncapped, else `n = min(n_req, cap)`.
- If `n > m`, `n - m` fresh independent seeds are drawn. The top-up is
  blinded: its size depends only on `s_first`, never on the first-stage mean.
- Family mean is over all `n` seeds. A family is flagged iff the rule's flag
  condition below holds. Joint flag (per repetition) iff at least one of the
  six families is flagged.
- "Needs more than the cap" means `n_req > cap` (before capping).

## Rules compared (same draws for all three)

- **(a) Stein 0.85% (Exp5 rule):** `mult = t^2`, `t` the one-sided 0.85%
  point (quantile 0.9915) of Student t with `m - 1` df. Flag iff
  family mean over all `n` seeds `< -1`pp.
- **(b) Stein 0.4%:** identical except `mult = t^2` with `t` the one-sided
  0.4% point (quantile 0.996) of Student t with `m - 1` df (larger `n_req`).
  Flag iff family mean `< -1`pp.
- **(c) Stein 0.85% sample size + Johnson gate:** sample size exactly as
  rule (a) (same `n_req`, same cap, same seeds). Flag iff family mean
  `< -1`pp **AND** `t_J < -t(0.9915, n - 1)`, where `t(0.9915, n - 1)` is
  the 0.9915 quantile of Student t with `n - 1` df and

  ```
  t_J = [ xbar + k / (6 s^2 n) + k xbar^2 / (3 s^4) ] * sqrt(n) / s
  ```

  with `xbar`, `s`, and `k` all computed over all `n` seeds of that family:
  `xbar` the sample mean (pp), `s` the sample SD (denominator `n - 1`, pp),
  and `k = (1/n) * sum_i (x_i - xbar)^3` the sample third central moment
  (pp^3, denominator `n`, not an unbiased estimator). Edge case `s = 0`
  (probability zero for these continuous shapes): `t_J` is `-inf` if
  `xbar < 0`, `+inf` if `xbar > 0`, else 0.

### Formula verification (done before writing the script)

The brief's `t_J` is Johnson's (1978) modified t statistic for asymmetrical
populations. The general form (e.g. Tzeng & Chen 2019, Cogent Mathematics &
Statistics, https://www.tandfonline.com/doi/full/10.1080/25742558.2019.1588191,
eq. for `t_1`) is

```
t_1 = [ (xbar - mu0) + mu3hat / (6 S^2 n) + mu3hat (xbar - mu0)^2 / (3 S^4) ]
      / (S / sqrt(n)),   mu3hat = sum_i (x_i - xbar)^3 / n,
```

referred to Student t with `n - 1` df. The brief's formula is exactly this
with `mu0 = 0` (so `x` in the brief is `xbar - 0 = xbar`), `k = mu3hat`, and
division by `S/sqrt(n)` written as multiplication by `sqrt(n)/s`. It is
dimensionally consistent (both correction terms are in pp) and sign-consistent
for the intended use: positive skewness (`k > 0`) adds a positive correction,
making `t_J` less negative than the ordinary t statistic, so the gate in
rule (c) is harder to pass exactly where Exp5 showed false breaches inflate.

**Frozen interpretation:** `mu0 = 0`. If `mu0 = -1`pp (testing against the
floor itself) was intended instead, this protocol must be amended and
recommitted before any run; the two are different rules and the choice may
not be made after seeing outcomes.

## Design grid

- 200,000 repetitions per cell; six families per repetition; floor -1pp.
- First stage `m` in {24, 52}.
- True SD in {2, 3, 4} pp (shared by all six families within a cell).
- Cap in {none, 128}.
- Rules {(a), (b), (c)} as above, evaluated on the same draws.
- Shapes (standardized to mean 0, SD 1, then scaled by the true SD):
  - Shifted lognormal with skewness in {0, 0.05, 0.1, 0.15, 0.25, 0.5, 1}.
    Skewness 0 is the normal limit. For skewness `g > 0`, `u` solves
    `u^3 + 3u = g`, `a = sqrt(log(1 + u^2))`, and the standardized draw is
    `(exp(aZ - a^2/2) - 1) / u` for `Z ~ N(0,1)` (mean 0, variance 1,
    skewness `g`), exactly as in Exp5.
  - Student t with 5 df, scaled to SD 1 before the SD grid is applied:
    standardized draw `T_5 / sqrt(5/3)` (variance of `T_5` is `5/3`), then
    multiplied by the cell SD in {2, 3, 4}pp. **Descriptive only** (below).
- Scenarios (true family means), all on the same draws:
  - **Zero:** all six families true mean 0. Every flag is a false breach.
  - **Harm -1.5:** family 0 true mean -1.5pp, other five 0.
  - **Harm -2:** family 0 true mean -2pp, other five 0.
  A true-mean shift changes neither `s_first`, `n_req`, `s`, nor `k`; it
  shifts that family's `xbar` (and hence its `t_J`) by the shift. Detection
  is therefore evaluated exactly on the zero-scenario draws, not re-drawn.
- Output rows: 8 shapes x 2 `m` x 3 SD x 2 caps x 3 rules x 3 scenarios
  = 864 cells.

## Random numbers and computation

- Script: `exp5b_floor_rule.py` in this directory (committed with this
  protocol, before the run).
- **New master seed 20270101**, chosen and documented here before any run
  (the preparation date; deliberately different from Exp5's 20261231; no seed
  was tried or searched). Each (shape, `m`) task uses an independent stream
  `SeedSequence([20270101, shape_index, m])`, processed in chunks of 5,000
  repetitions; chunk size is part of the stream definition. Shape index is
  the position in the script's `SHAPES` list (lognormal skewness ascending,
  then t5).
- Common random numbers: within a (shape, `m`) task, the same standardized
  first-stage draws and the same standardized top-up pool are reused across
  SD, cap, rule, and scenario cells. Marginal rates per cell are unaffected;
  comparisons across those cells are paired. In particular all three rules
  see identical draws, as required.
- The top-up pool per family is generated up to the largest `n` any cell in
  the task can require (SD 4pp, rule (b) multiplier, uncapped); prefix sums
  of the pool's first, second, and third powers give the exact mean, sample
  SD, and third central moment over any smaller `n`. No normal approximation
  is used anywhere.
- Parallelism across (shape, `m`) tasks does not change any stream or result.

## Reported quantities (every cell)

- Joint flag rate (any of six families flagged) with Monte Carlo SE
  `sqrt(p(1-p)/200000)`. In the zero scenario this is the joint false-breach
  rate; in harm scenarios it is reported as a secondary quantity only.
- Family-0 flag rate with MCSE. In harm scenarios this is the **detection
  rate** (the harmed family itself flagged; flags of the five zero families
  do not count as detection). In the zero scenario it is the per-family
  false-flag rate of family 0.
- `P(any family needs more than the cap)` with MCSE for cap-128 cells;
  `null` (not applicable) for uncapped cells.
- Mean total seeds (mean over repetitions of the sum of actual `n` over the
  six families) with its MCSE (SD of the per-repetition total / sqrt(200000)).
  Identical across scenarios within (shape, `m`, SD, cap, rule); repeated in
  every row for completeness.

## Decision rules (committed first)

Applied per rule, to **uncapped** cells only:

- **Skew tolerance:** the largest skewness `g` in {0, 0.05, 0.1, 0.15, 0.25,
  0.5, 1} such that at `g` and at every lower grid skewness, every uncapped
  cell (`m` in {24, 52} x SD in {2, 3, 4}pp, zero scenario) has joint
  false-breach rate `<= 5.2%`. If even skewness 0 fails, tolerance is
  reported as none (fails at 0). If skewness 1 passes, tolerance is 1, the
  grid maximum — that licenses no claim beyond skewness 1.
- **Candidate:** a rule is a candidate iff tolerance `>= 0.5` **and** its
  harm -1.5 detection rate is `>= 80%` in every normal (skewness 0),
  uncapped cell (`m` x SD = 6 cells).
- If **no** rule is a candidate, the verdict is: **no rule supports an
  unconditional 5% claim.** If at least one rule is a candidate, the
  candidate(s) are named, and any 5% claim for a candidate remains
  conditional on skewness at or below its measured tolerance (and on the
  tested `m`/SD range and no binding cap); it is not unconditional beyond
  the tested grid.
- **H(a)** is supported iff the maximum joint false-breach rate of rule (a)
  over uncapped cells at skewness 0.25 exceeds 5.2% (equivalently,
  tolerance of (a) is below 0.25); otherwise H(a) is not supported.
- **Sanity check (not a candidate criterion):** rule (a), normal, uncapped,
  harm -2 detection should be `>= 99.15%` (= 1 - 0.85%, the Stein one-sided
  level) in every `m` x SD cell, up to Monte Carlo error. If any such cell
  falls below 99.15% by more than its MCSE, interpretation halts and the
  implementation/interpretation is audited before any verdict is drawn; the
  original output is preserved either way.
- **t5 and capped cells are descriptive only.** No tolerance, candidate, or
  hypothesis verdict is taken from them. A t5 or cap-128 joint false-breach
  rate above 5.2% must be stated as a condition on any 5% claim (shape /
  cap), exactly as skewed cells were handled in Exp5.
- Harm -2 detection for rules (b) and (c), and harm detection under
  skewness/t5/cap, are descriptive; only the -1.5 normal uncapped detection
  enters the candidate rule.

## Run command (after this protocol+script commit is approved)

```
cd experiments/e1-depth-aware-admission
python3 exp5b_floor_rule.py --out exp5b_results.json
```

No threshold, grid value, seed, formula, or interpretation above may change
after outcomes are computed. A bug fix after the run requires a new commit
stating what changed and a full rerun; the original output is preserved.
