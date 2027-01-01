# Sigma plausibility deviation note — 2026-12-31

Original rule, script and report unchanged. Admission-First FAIL stands.
This note records the deviation Claude identified in Board debate 13 and
adds the full verdict script (sigma_plausibility_verdict.py, same folder),
which asserts and stops on structural mismatch.

Deviation: the committed rule defined SE as the SD of a 20,000-draw
stratified cluster bootstrap and said an SE mismatch stops the verdict.
The report instead reproduced the published SEs with the analytic
stratified cluster formula. Under the rule as committed the outcome was
stop, no verdict; PASS was declared without recording this. The analytic
formula matches PROTOCOL.md section 8.2; the bootstrap SD is expected to
be about sqrt(7/8)=0.935 of it with 8 configs per family. Recomputed
side by side (bootstrap seed 20261229), ratios are 0.927-0.941 for all
12 CAND contrasts, so the mismatch is fully explained by the definition
change, not by data disagreement. Full table in script output below.

Input: heldout_raw.csv SHA-256
65aae2b4523d97656beae06cc7916c9b353c41d54d0fae809c00d1b6957af20f
(raw not in this repository). The 64 config-level seed variances of the
A1(+1)-A1(0) paired difference are printed by the script; s_f, R, R_c
reproduce: R 1.33e-15, R_c 2.96e-07, bootstrap upper95 1.41e-10
(reported 1.6e-10; same order, bootstrap implementation detail).
Tail probabilities near 1e-15 are negligible-under-normality statements,
not measured risks. R covers zero-effect families only; the estimated
F3 effect itself is below -1pp, so low seed noise does not make floor
breaches rare there. Keep-8-seeds wording is limited to this contrast;
no E1 seed-count advice.

Script output (2026-12-31 rerun):

```
balanced rates: {'A0': 63.886, 'A1(+1)': 63.425, 'A1(+2)': 63.027, 'A1(-1)': 62.18, 'A1(-2)': 60.846, 'A1(0)': 63.583, 'A4': 64.177, 'A5': 63.944, 'CAND': 63.717, 'LRU': 57.217, 'SECONDARY': 63.739, 'TinyLFU-LRU': 63.405, 'W-TinyLFU-FW': 63.844}
contrast CAND-A0: theta -0.168 SE_analytic 0.157 SE_bootstrap 0.146 ratio 0.932
contrast CAND-A1(+1): theta 0.292 SE_analytic 0.082 SE_bootstrap 0.077 ratio 0.935
contrast CAND-A1(+2): theta 0.691 SE_analytic 0.114 SE_bootstrap 0.106 ratio 0.931
contrast CAND-A1(-1): theta 1.537 SE_analytic 0.751 SE_bootstrap 0.703 ratio 0.935
contrast CAND-A1(-2): theta 2.871 SE_analytic 0.873 SE_bootstrap 0.822 ratio 0.941
contrast CAND-A1(0): theta 0.134 SE_analytic 0.024 SE_bootstrap 0.022 ratio 0.936
contrast CAND-A4: theta -0.459 SE_analytic 0.086 SE_bootstrap 0.081 ratio 0.938
contrast CAND-A5: theta -0.227 SE_analytic 0.074 SE_bootstrap 0.069 ratio 0.934
contrast CAND-LRU: theta 6.500 SE_analytic 0.977 SE_bootstrap 0.912 ratio 0.934
contrast CAND-SECONDARY: theta -0.022 SE_analytic 0.283 SE_bootstrap 0.263 ratio 0.927
contrast CAND-TinyLFU-LRU: theta 0.312 SE_analytic 0.112 SE_bootstrap 0.104 ratio 0.932
contrast CAND-W-TinyLFU-FW: theta -0.127 SE_analytic 0.073 SE_bootstrap 0.068 ratio 0.937
s_f: {'F1': 0.202, 'F2': 0.155, 'F3': 0.36, 'F4': 0.128, 'F5': 0.234, 'F6': 0.149, 'F7': 0.33, 'F8': 0.282}
R 1.33e-15
R_c 2.96e-07
R bootstrap one-sided upper95 1.41e-10
config variances:
F1 config 0 var 0.0723
F1 config 1 var 0.0078
F1 config 2 var 0.0573
F1 config 3 var 0.0299
F1 config 4 var 0.0246
F1 config 5 var 0.1154
F1 config 6 var 0.0021
F1 config 7 var 0.0168
F2 config 0 var 0.0134
F2 config 1 var 0.0171
F2 config 2 var 0.0349
F2 config 3 var 0.0291
F2 config 4 var 0.0203
F2 config 5 var 0.0289
F2 config 6 var 0.0210
F2 config 7 var 0.0276
F3 config 0 var 0.1052
F3 config 1 var 0.2197
F3 config 2 var 0.0309
F3 config 3 var 0.1471
F3 config 4 var 0.0903
F3 config 5 var 0.3923
F3 config 6 var 0.0165
F3 config 7 var 0.0358
F4 config 0 var 0.0023
F4 config 1 var 0.0251
F4 config 2 var 0.0361
F4 config 3 var 0.0026
F4 config 4 var 0.0208
F4 config 5 var 0.0189
F4 config 6 var 0.0141
F4 config 7 var 0.0106
F5 config 0 var 0.1050
F5 config 1 var 0.1657
F5 config 2 var 0.0218
F5 config 3 var 0.0328
F5 config 4 var 0.0286
F5 config 5 var 0.0161
F5 config 6 var 0.0409
F5 config 7 var 0.0255
F6 config 0 var 0.0182
F6 config 1 var 0.0203
F6 config 2 var 0.0047
F6 config 3 var 0.0295
F6 config 4 var 0.0169
F6 config 5 var 0.0344
F6 config 6 var 0.0297
F6 config 7 var 0.0229
F7 config 0 var 0.1216
F7 config 1 var 0.0917
F7 config 2 var 0.0375
F7 config 3 var 0.0298
F7 config 4 var 0.1744
F7 config 5 var 0.1091
F7 config 6 var 0.2302
F7 config 7 var 0.0748
F8 config 0 var 0.0576
F8 config 1 var 0.0443
F8 config 2 var 0.1333
F8 config 3 var 0.0451
F8 config 4 var 0.0930
F8 config 5 var 0.0586
F8 config 6 var 0.0720
F8 config 7 var 0.1310
```
