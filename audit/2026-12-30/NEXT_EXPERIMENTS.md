# Next Experiments — five, prioritized (2026-12-30)

Constraints: free Kaggle T4 / local CPU only; no paid infra, no card, no
work machine. Each needs a new frozen protocol before data; thresholds
below are proposed preregistrations, not retrofits.

## E1. Depth-weighted compute-saved admission (CPU sim)
- Question: does admission dominance survive when block value = recompute
  cost by prefix depth, and does depth-aware admission beat static
  admission-LRU?
- Design: prefix-tree trace generator (shared trunks, branching, one-hit
  prompts), block sizes/depths explicit; policies LRU, static
  admission-LRU, ARC, depth-aware admission, Belady bound.
- Primary metric: compute saved (weighted), secondary hit rate.
- Gate: depth-aware ≥ +2pp compute-saved over best static, lower CI >0,
  on fresh held-out families; safety floor −1pp per family.
- Failure: ≤ static → metric critique confirmed, mechanism closed.

## E2. State-context relaxation gate (CPU sim)
- Question: can trigger-context state (recent trigger density, cyclic
  signature) separate false relaxation from genuine recovery where key
  properties failed (iter14/15)?
- Design: drift9 + state gate; fresh regimes incl. cyclic-mix variants
  with new parameters; ARC + m1 comparators.
- Gate: suite excl. pure-cyclic ≥ ARC +0.50pp AND cyclic-mix guards
  ≥ −1.00pp vs m1 AND excl-mix ≥ 0.00pp vs ARC (anti-iter14-trap).
- Failure: any guard breach closes relaxation-gating line.

## E3. Prefetch gate endpoint, matched controls (CPU sim → T4 smoke)
- Question: does confidence gating improve endpoint cost under bandwidth
  contention, or only proxy accuracy?
- Design: 2 predictors (stride-like, learned) × gate on/off, contention
  sweep; pollution and queueing explicit.
- Gate: gated endpoint cost ≥10% below ungated same-predictor at matched
  coverage, and break-even precision predicted by cost model within ±0.1.
- Failure: proxy-only gain = publishable negative boundary result.

## E4. Sketch-aging confirmatory (CPU)
- Question: A4 diagnostic (+0.291pp, all margins positive) — real?
- Design: A4 as candidate vs frozen claim set incl. static admission and
  W-TinyLFU-FW; fresh held-out, powered for 0.5pp (state power honestly;
  if underpowered, say so before running).
- Gate: min_p ≥ +0.50pp, simultaneous lower bounds >0, CPU ≤1.2x.
- Failure: adaptivity-over-static-admission closes as a program claim.

## E5. Quantization pilot Q1/Q2 as frozen (T4 ≤3h)
- Execute existing frozen protocol unchanged: Spearman ≥0.70 held-out
  family and ≥0.10 over position heuristic; ≥10% ΔPPL at 3.0/4.0 bpw
  real budget. Both gates or clean FAIL and closure. No Gemma.
