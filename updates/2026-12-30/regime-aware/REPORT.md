# Regime-Aware Memory Orchestration — Technical Report

Verdict: **FAIL** against preregistered gates (G1 not met by either controller).
Original Aged LFU FAIL unchanged. No frozen experiment modified.

## Environment / GPU
Local VM has **no GPU** (no nvidia-smi), 4 CPU, ~7.8GB RAM. Simulator is CPU-bound;
ML detector is small numpy logistic regression. T4 was not used and is not claimed:
forcing Kaggle would add queue/transfer, no scientific benefit at this scale
(full run 95s CPU). If scale grows (trace-level ML, 100x traces), T4 becomes relevant.

## Design
Cap 128, N=30,000, paired traces. Experts: LRU, LFU, Aged LFU, W-TinyLFU-like
(documented simplification), Admission-LRU (TinyLFU-sketch admission/bypass).
Controllers use online shadow experts (past only, no future transitions), adopt selected
expert state on switch, charged 25 hit-equivalents/switch + shadow overhead (5 caches).
Statistical: switch if shadow hit-rate (last 1000) beats current by hysteresis 0.02
(val-chosen), dwell 500. ML: multiclass logistic on past-window workload+shadow features,
train acc 69.8% (3,584 windows), train/val/test split by config+seed; mixed-regime family
held out entirely. Held-out: 8 configs x 12 seeds = 96 traces.

## Held-out results (cost-adjusted)
Fixed means: LRU 57.0%, LFU 54.5%, Aged 56.8%, W-TinyLFU-like 58.4%, **Admission 65.4%**
(best fixed, chosen on validation where it also led 67.2%).
- Statistical controller 66.9%: **+1.47pp vs Admission, CI95 [+0.93,+2.00]**, median +0.30,
  regret vs per-trace best fixed mean +0.03pp / median 0.24pp, switches 0.067/1000 median.
- ML controller 65.9%: +0.54pp CI [+0.21,+0.88], regret mean 0.95pp, switches 0.117/1000.
  ML is worse than the statistical detector — features/labels add noise, no benefit here.
- By config (stat vs Admission): fast drift pl2000 +6.95pp, mixed +3.43, bursty +1.84,
  scan +0.51, returning +0.14, slow-overlap -0.11, cyclic256 -0.51, uniform -0.49.
- Detection (mixed): switch after 80% of transitions, median delay 1000 requests.
- Switch-cost sensitivity vs Admission (stat): cost0 +1.76, 10 +1.65, 25 +1.47, 50 +1.18pp.
  Even free switching does not reach 2pp. ML at cost50: -0.05pp.

## Gates
G1 mean>=2pp: FAIL both. G2 CI>0: pass. G3 median regret<=2: pass.
G4 no family <-3pp: pass. G5 switch rate: pass. **Overall FAIL.**

## Interpretation — where adaptivity does/doesn't pay
The big finding is not the controller: **admission/bypass is the dominant fixed policy**
(+8.4pp over LRU held-out), rescuing cyclic (79.6% vs 0% all others at ws160) and scan.
Once admission is in the expert set, regime selection adds only ~1.5pp, concentrated in
fast drift (+6.95) and mixed regimes (+3.43) where LRU-family wins and admission lags.
Exploratory grid (phase_len x overlap): controller tracks best expert closely
(regret heatmap), LRU wins fast/low-overlap, admission/W-TinyLFU win slow/high-overlap,
LFU collapses under drift, Aged LFU intermediate everywhere, best nowhere by much.
W-TinyLFU-like failed cyclic (0%): equal sketch counts never admit — implementation
limitation vs Caffeine (randomized admission), recorded, not hidden.

## Limitations
Shadow-expert architecture pays 5x cache metadata/compute (measured runtime, not modeled
in hit rate beyond switch cost); synthetic traces, equal-size blocks, no prefix contiguity,
transfer cost, concurrency, or real trace; ML detector small; W-TinyLFU not faithful;
controller initial expert LRU penalizes cyclic/uniform slightly (-0.5pp).

## Recommendation
Do not pursue regime orchestration over an admission baseline at this scale: FAIL.
Next experiment if any: admission-first architecture with drift-triggered bypass relaxation
(target fast-drift/mixed where controller gained), preregistered, real traces if available.
That is a new hypothesis, not a retune of this one.

## Artifacts
PROTOCOL.md, lab.py, results/{summary.json,grid.csv,test.csv,val.csv,ml_model.npz},
plots/{heldout.png,grid_regret.png}. Reproduce: `python3 lab.py` (~95s).
