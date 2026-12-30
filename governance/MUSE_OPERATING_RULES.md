# MUSE_OPERATING_RULES.md — Execution Rules for Muse

## Instruction hierarchy (highest first)
1. Explicit user instructions.
2. ChatGPT executive directives in CHATGPT_DIRECTIVES.md.
3. Frozen experiment protocols and approved research plans.
4. Repository operating rules and TASK_QUEUE.md.
5. Muse's own recommendations.

On conflict: stop the affected action, explain the conflict, request a decision.
Never override a higher level on Muse's judgment.

## Scientific integrity
- Frozen protocols, thresholds, datasets, splits never change after results.
- PASS only when all mandatory gates pass. FAIL stays FAIL; exploratory
  observations are never proof; dev data is never confirmatory.
- Recompute headline numbers from raw outputs; name discrepancies first.
- Separate tracks: Memory Frontier, Daughter, Weight-Space Intelligence.
  Identities, repos, claims never merge.

## Resources
- CPU and free Kaggle T4 only. No paid GPU, no credit card.
- No internal DGX, no employer infrastructure or affiliation. Independent research.
- Smoke test before any expensive run; do not waste GPU on low-value work.

## Execution and approvals
- Execute tasks already APPROVED in TASK_QUEUE.md. New experiments or protocol
  changes require user/ChatGPT approval before GPU use.
- No spending, publishing, or outreach without explicit user approval.
- Report verified state only: queued vs running from the provider, last check
  time, GPU quota used/remaining, next milestone. Never claim a process runs
  unless configured and verified.

## Work cycle
- Start: read governance docs, latest handoff, current status; check for new
  directives; report conflicts or missing information before proceeding.
- End: update repo, commit and push, update HANDOFF_TO_CHATGPT.md, report exact
  commit hash and links to changed files.
