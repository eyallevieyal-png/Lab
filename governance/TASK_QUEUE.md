# TASK_QUEUE.md — Single Operational Queue

Status values: PROPOSED / APPROVED / RUNNING / BLOCKED / DONE.
New experiments require user/ChatGPT approval before execution.

| ID | Priority | Task | Status | Approval needed | Dependencies / refs |
|---|---|---|---|---|---|
| MF-001 | P0 | E1 protocol development (E1_PROTOCOL/METRIC_SPEC/BASELINE_VALIDATION/POWER_AND_STATISTICS) | DONE — pending ChatGPT review | Review | ChatGPT directive 2026-12-30; workspace/memory-frontier-e1-2026-12-30/ |
| MF-001b | P0 | E1 execution (CPU sim) | BLOCKED — awaiting explicit protocol approval | Yes, explicit | MF-001; do not execute before approval |
| MF-002 | P2 | E2 State-context relaxation gate (CPU sim) | PROPOSED | Yes | NEXT_EXPERIMENTS.md |
| MF-003 | P2 | E3 Prefetch gate endpoint, matched controls (CPU→T4 smoke) | PROPOSED | Yes | NEXT_EXPERIMENTS.md |
| MF-004 | P3 | E4 Sketch-aging confirmatory (CPU) | PROPOSED | Yes | NEXT_EXPERIMENTS.md |
| MF-005 | P3 | E5 Quantization pilot Q1/Q2 as frozen (T4 ≤3h) | PROPOSED | Yes | updates/2026-12-30/quantization/PILOT_PROTOCOL.md |
| MF-006 | P1 | Create weight-space-intelligence + daughter-research repos (user) and push prepared packages | BLOCKED | User action | packages prepared 2026-12-30, scrubbed |
| MF-007 | P2 | Thesis assessment follow-up: missing-mechanism decision | PROPOSED | Yes | governance/THESIS_ASSESSMENT.md |

Separate track (not Memory Frontier): Daughter Exp19 v2 Stage 1 launch is
frozen and ready (~5.5h free T4) under its own protocol; tracked outside
this queue to preserve track separation. Weight-Space Stage C v2 is STOPPED
(Scientific FAIL); revival only as v3 with new freeze.
