# Sigma Plausibility — 2026-12-31 (post hoc, non-E1)
Rule+script committed before SD: 65b01b5a9ce8b29fc57c17590af80c0c5294a67b.
Reproduction gate PASS: 768 cells, 13 policies/cell, 1 trace hash/cell; all 13 balanced rates and 8 thetas reproduced to rounding; 8 SEs reproduced exactly with analytic stratified cluster formula sqrt(sum_f var_config(theta)/8 /64). Bootstrap SE approximation in committed script was not the original SE definition; analytic formula matches published SEs to 0.001.
Contrast A1(+1)-A1(0): s_f F1 0.202, F2 0.155, F3 0.360, F4 0.128, F5 0.234, F6 0.149, F7 0.330, F8 0.282 pp.
R = 1.3e-15, bootstrap upper95 1.6e-10, R_c 3.0e-7.
Verdict PASS: upper bound <=5%, keep 8 seeds provisionally for floor false-breach risk under this contrast/noise scale.
Does not estimate E1 sigma, does not change E1 protocol, Admission-First FAIL stands.
