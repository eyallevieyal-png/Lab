# DECISION_LOG.md

## 2026-12-30
- Governance adopted: ChatGPT = executive research director / strategic
  authority; Muse = autonomous research and execution agent. Explicit user
  instructions remain highest in the hierarchy. Consequence: new experiments
  enter TASK_QUEUE.md as PROPOSED and need approval before GPU use.
- Lab updates published to GitHub Lab repo, commit 8febfc0
  (updates/2026-12-30). Repo is public; packages scrubbed of personal data,
  secrets, test/sealed data.
- Research Director audit published, commit bc4cde5 (audit/2026-12-30).
  Verdicts: Aged LFU FAIL, Regime-Aware FAIL, Admission-First conclusive
  FAIL, exploratory iter14/15 FAIL. Only robust positive: admission/bypass
  ≈ +6.5pp over LRU; every adaptive layer above static admission failed by
  mechanism (oracle timing, free switching, key-property gating).
- Daughter and Weight-Space remain independent projects with separate repos
  (creation pending user action; app cannot create repositories).
- Resource constraint confirmed: CPU + free Kaggle T4 only; no DGX, no
  employer infrastructure.
- ChatGPT Executive Directive 2026-12-30 (E1 Protocol Gate, P0) received
  verbatim into CHATGPT_DIRECTIVES.md. Audit bc4cde5 accepted. E1 approved
  for protocol development/review only, NOT execution. Protocol package
  produced (E1_PROTOCOL, E1_METRIC_SPEC, E1_BASELINE_VALIDATION,
  E1_POWER_AND_STATISTICS); execution BLOCKED pending explicit approval.
  Key design decisions: estimands A (admission vs LRU under compute-saved,
  +1pp materiality) and B (depth-aware vs static admission, +2pp gate)
  separated; Belady/MIN proven non-optimal for compute-saved by
  counterexample, demoted to labeled reference; prior classifications
  unchanged.
