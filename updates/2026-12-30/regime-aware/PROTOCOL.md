# Regime-Aware Memory Orchestration Lab — Protocol (written before held-out evaluation)

Separate experiment. Original Aged LFU FAIL (+1.67pp vs preregistered 3pp) unchanged.
No frozen experiment modified.

## Environment finding
Local VM: no GPU (no nvidia-smi), 4 CPU, ~7.8GB RAM, Python 3.12, numpy/scipy/matplotlib, no sklearn.
Core simulator is CPU-bound; ML detector is small (multiclass logistic regression, numpy).
Forcing T4 (Kaggle) would add queue/transfer with no scientific benefit at this scale;
a Kaggle-ready script is provided but GPU execution is NOT claimed. This is recorded, not hidden.

## Question
Can an online controller, with no future phase information, select among memory policies
and beat the best single fixed policy across changing workloads, after switching costs?

## Controller model (legitimate online, no future info)
Shadow experts: each baseline policy is simulated online on the same past trace.
The controller periodically selects an expert; actual hits = selected expert's hits
(state adoption on switch). Charged: 25 hit-equivalents per switch (state transfer of
128 entries + metadata rebuild; sensitivity 0/10/25/50 reported), plus shadow overhead
measured in runtime/metadata (5 shadow caches). This is an upper-bound-ish architecture:
it pays memory/compute for shadows, which is reported, not hidden.

## Primary metric
Cost-adjusted hit rate (pp) of controller minus best single fixed policy, where
"best single fixed" is chosen on validation only, evaluated on held-out test traces (paired).

## Proposed gates (fixed before held-out run)
- G1: mean paired improvement over validation-chosen best fixed >= +2.0pp on held-out.
  Justification: prior Aged LFU gain was +1.62pp and judged not practically meaningful
  vs 3pp; 2pp over the *best* fixed (harder baseline) after costs is a meaningful bar.
- G2: 95% CI (paired t over held-out traces) lower bound > 0.
- G3: median regret vs per-trace best fixed <= 2.0pp (controller tracks regime best).
- G4: no held-out family mean worse than best fixed by >3pp (no catastrophic regime).
- G5: switch rate <= 1 per 1000 requests median (stability/overhead).
PASS requires G1-G5 for at least one controller. Exploratory grid results are separate
and do not count toward gates. Thresholds not tuned after held-out.

## Splits
Train: parameter combos set A, seeds 41001-41008. Validation: combos set B, seeds 42001-42006
(hysteresis/dwell chosen here only). Held-out test: unseen combos + mixed-regime sequences
(family never in train/val), seeds 43001-43012. ML detector trained on train, early-stopped/
selected on val, frozen before test. Labels = best shadow expert next window (past-only features).

## Policies
LRU, LFU (ghost counts), Aged LFU (halve/5000), W-TinyLFU-like (1% window, SLRU main
20/80 probation/protected, TinyLFU sketch admission, aging sample 10*cap; documented
simplification, not Caffeine-faithful), Admission-LRU (admit iff sketch count > LRU victim).
Cap=128, N=30000, paired traces.
