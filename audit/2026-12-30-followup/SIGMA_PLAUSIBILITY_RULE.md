# Sigma Plausibility Rule — 2026-12-31 (post hoc, non-E1)
Committed with script before computing any SD. Board task 125, 0 GPU, $0.
Contrast A1(+1)-A1(0), primary held-out rows only (split=heldout, families F1-F8).
Gate before verdict: reproduce 13 published balanced rates and 8 contrasts with SEs to rounding; confirm 768 cells (8 fam x 8 config x 12 seeds) each one trace hash shared by 13 policies. Any mismatch: stop, no verdict.
Balanced rate: mean over families of mean over configs of mean over seeds of adj_rate_c5. Contrast theta_p = balanced(CAND)-balanced(p). SE: stratified cluster bootstrap within families resampling configs, 20000, seed 20261229, SD of bootstrap thetas (per protocol 8.2 approximation; exact original analysis script not in repo - mismatch on SE stops verdict).
s_f = sqrt(mean within-config seed variance of paired difference in family f); p_f=Phi(-sqrt(8)/s_f), 0 if s_f=0; R=1-(1-mean p_f)^6.
Bootstrap configs within family 10000, seed 20261231, one-sided 95% upper bound of R.
PASS upper<=5% keep 8 seeds provisionally; FAIL point R>5% recommend smallest n; else INCONCLUSIVE. Sensitivity R_c per-config p averaged.
Does not estimate E1 sigma or change E1 protocol.
