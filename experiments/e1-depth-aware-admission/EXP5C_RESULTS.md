# Experiment 12 results — Exp5c negative skewness and cap

Verdict: U PASS; C SD limit 4.5pp (passes SD 2/3/4/4.5, fails SD 5).
New synthetic design analysis, not E1 evidence; Exp9 unchanged.
C is informed by seen Exp9 capped cells, not blind. CPU, 0 GPU, $0,
one run, seed 20270102, 200,000 reps/cell, 360 cells, runtime
73.9s. Protocol+script pushed
f352d05dc0631c72af2f86aae05f538aba057a92 before the run, raw sha256
verified. Canonical results sha256 without runtime: 44c16f27eb6c35f1f135a61692a84c7b48531e160de48b299a86dd7468918499.
All 360 cells with MC SE, P(any over cap) and mean total seeds are
in exp5c_results.json. E1 remains BLOCKED.

## Decision

- U PASS: minimum -1.5pp detection at skewness -0.5/-0.25, uncapped,
  SD 2-4 is 0.90252 (>= 0.80), at skewness -0.5,
  m=52, SD 4.
- C by SD (cap 128, skewness -0.5..0.5, both m): SD 2.0: PASS (max joint false 0.02286, min detection 0.91207); SD 3.0: PASS (max joint false 0.03857, min detection 0.90456); SD 4.0: PASS (max joint false 0.03789, min detection 0.89967); SD 4.5: PASS (max joint false 0.04707, min detection 0.88879); SD 5.0: FAIL (max joint false 0.07533, min detection 0.86874).
  SD limit = 4.5pp.

## Predictions vs outcome

- U passes, minimum about 90.5% at -0.5: outcome 90.252% (deviation
  -0.25pp from the point prediction).
- Worst uncapped -2pp miss about 0.66% at -0.5: outcome 0.6525%.
  About 1.08% at -1: outcome 1.102%.
- C passes at SD 4: yes. Fails at SD 5, about 7% joint normal:
  outcome max joint false 7.533% (skewness -0.5); normal cells
  7.236% (m=24) and 6.916% (m=52). SD 4.5 uncertain: outcome PASS
  (max joint false 4.7075%, min detection 88.879%).

## Consistency and descriptive

Exp9 shared cells: 216 comparisons (108 cells x joint/family-0),
worst z = 2.595 combined MC SE,
no breach over 4 SE. Descriptive: skewness -1 uncapped -1.5pp
detection minimum (SD 2-4) 89.21%; uncapped SD 4.5/5 cells are in
the JSON and carry no verdict.
