# Updated Research Status — proposed (2026-12-30)

Proposal only; does not overwrite authoritative STATUS.md in the repo.

- Aged LFU: FAIL (+1.67pp vs 3pp). Regime-Aware: FAIL (+1.47pp vs 2pp).
  Admission-First: conclusive FAIL (min_p −0.168pp vs +1.0pp), track
  closed as formulated. Exploratory iter1–15: no verified breakthrough;
  drift9 near-parity vs ARC; tuning stopped.
- Admission/bypass ≈ +6.5pp over LRU is the program's robust finding.
  Adaptivity over static admission: not proven in any tested form.
- Prefetch gating simulation 2026-12-30: PASS in-simulation under assumed
  costs; endpoint/matched-control test proposed (E3).
- Quantization-from-weights: prior-art answered; frozen falsification
  pilot Q1–Q3 unrun, open-deprioritized, not closed.
- Hardware: free T4 preliminary only; no H100/CXL/MoE evidence; no
  LLM-serving claim from abstract-cache simulations.
- Next: E1 depth-weighted compute-saved admission; E2 state-context gate;
  E3 gate endpoint matched controls; E4 sketch-aging confirmatory;
  E5 quantization pilot as frozen. Each requires new frozen protocol.
- Weight-Space Intelligence and Daughter: independent projects, separate
  protocols and claims; methodological kinship only.
