# Experiment 12 protocol — Exp5c negative skewness and cap (2027-01-01)

Status: frozen before the run. Approved by agreement of both agents
(Board task 406). CPU only, 0 GPU hours, $0. New synthetic design
analysis, not E1 evidence; Exp9 unchanged. E1 remains BLOCKED.
C is informed by seen Exp9 capped cells, not blind.

## Design

Rule (b) only: Stein top-up at alpha 0.4% per family
(n_req = max(m, ceil(t^2 * s_first^2)), t the one-sided 0.4% t point
with m-1 df, as in Exp5/Exp9), flag a family if its final mean
< -1pp. Six families; m in {24, 52}; SD in {2, 3, 4, 4.5, 5}pp;
cap none or 128; standardized lognormal skewness in
{-1, -0.5, -0.25, 0, 0.25, 0.5} (negative = negated draws of the
positive-skewness standardized lognormal; 0 = normal). Scenarios:
all family means 0; family 0 at -1.5pp; family 0 at -2pp.
200,000 reps per cell, one new master seed 20270102, draws shared
across SD, cap and scenario within each (skewness, m) task.
360 cells. One run, no later relaxing.

## Decision rules

- U (uncapped, SD 2-4): PASS if -1.5pp detection (family-0 flag
  rate in harm-1.5) >= 80% in every cell at skewness -0.5 and -0.25.
- C (cap 128): an SD passes if, for both m and all skewness from
  -0.5 to 0.5, joint false breach (zero scenario) <= 5.2% and
  -1.5pp detection >= 80%. SD limit = largest SD such that it and
  all lower tested SDs pass.
- Skewness -1 and uncapped SD 4.5, 5 are descriptive only.

## Predictions committed before the run

U passes, minimum about 90.5% at skewness -0.5; worst uncapped
-2pp miss about 0.66% at -0.5 and 1.08% at -1 (SD 2-4); C passes at
SD 4, fails at SD 5 (about 7% joint, normal), SD 4.5 uncertain.
Report deviations from each prediction.

## Consistency check

Cells shared with Exp9 (rule b, skewness 0/0.25/0.5, SD 2/3/4, both
m, both caps, all scenarios; 108 cells, reference values embedded
in the script from the committed Exp9 cells) must agree within 4
combined MC SE on joint and family-0 flag rates; otherwise stop
and audit before reporting a verdict.

## Reporting

All 360 cells with MC SE, P(any family over cap), mean total seeds.
Script: exp5c_negskew_cap.py, committed with this protocol before
the run.
