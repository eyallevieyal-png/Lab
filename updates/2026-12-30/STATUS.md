# Memory Frontier Labs — Status (2026-12-30)

Independent personal research on adaptive AI infrastructure / memory
management. Not an employer project. Principle: prove when adaptive
memory management genuinely creates an advantage, and when it does not.

## Results through 2026-12-30

- **Aged LFU simulation: FAIL.** +1.67pp vs best fixed baseline against a
  preregistered 3pp gate. Diagnostic: advantage only in slow-overlap /
  returning regimes; collapses under fast drift (admission/bypass problem).
- **Regime-Aware lab (CPU): FAIL.** Admission-LRU 65.4% dominant baseline;
  statistical controller 66.9% (+1.47pp, below 2pp gate); ML no benefit.
- **Admission-First: conclusive FAIL (2026-12-28).** Candidate A2 63.72%,
  min_p -0.168pp vs static admission A0 63.89%; oracle-timed also negative.
  Admission itself is worth ~+6.5pp over LRU (57.22%); adaptivity over
  static admission was not proven. Track closed as formulated; reopening
  requires a new frozen protocol, a materially different mechanism, and
  fresh held-out data. No LLM-serving claim without separate evaluation.
- **Exploratory iterations 1-15:** drift9 near-parity (-0.105pp vs ARC),
  iter13-15 FAIL; tuning that line stopped. No verified breakthrough.
- **Quantization-sensitivity-from-weights:** already answered in the
  literature; not a flagship direction. Prior-art note and pilot protocol
  included.
- **Daily simulation 2026-12-30 (prefetch gating): PASS** under preregistered
  assumed costs: p=0.7 predictor accuracy cut mean cost 43.1% vs no-prefetch
  baseline; p=0.3 was 24.4% worse, with cache pollution visible in hit
  counts. Synthetic trace, assumed costs, single seed — simulation only.

## Hardware note
Free-tier T4 measurements only (preliminary_hardware); no H100 evidence.
