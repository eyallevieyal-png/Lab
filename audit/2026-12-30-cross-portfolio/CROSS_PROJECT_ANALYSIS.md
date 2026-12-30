# Cross-Project Analysis (2026-12-30)

> [L] also gained `discovery/2026-12-30/` (commit `b3e0aab`) during this audit; see the addendum (§3) of the Full audit. It adds no experimental results.

The three projects stay separate: different questions, protocols and claims. Nothing below pools data or results. References: **[L]** `4af99e1`, **[D]** `952c9a6`, **[W]** `e0d6125`.

## 1. Shared mechanisms

### 1.1 Threshold versus discrimination (the one substantive link between [D] and [W])
- [W] Stage C v2: fine-tuning moved the "Yes" rate from about 19% to 100% between arms while truth discrimination stayed at zero in both (`SMOKE_AUDIT`, D = AC − AW: −1.25pp and 0.00pp).
- [D] answer-only: semantic skin moves the YES criterion strongly while d′ stays near 0.7–0.8 (Full audit, Appendix A; post hoc).
- Common lesson: in small instruction-tuned models, a large change in a Yes/No rate can be a change of **threshold** with no change in **knowledge**. Both projects should report the two separately by default. [W] already does (B and D). [D] reports B (which is a criterion measure) and accuracy, but not sensitivity.
- **Speculation:** the two effects may share a mechanism (an affirmation prior). Nothing tests this; the models, tasks and manipulations differ.

### 1.2 Simple explanations absorbing "smart" ones ([L], with parallels)
- [L] plain aged LFU reproduces the Zipf gain (`EXP-LFU-001`); a fixed 0.5 threshold matches the theorem-derived gate on predictable traffic; static admission absorbs most of the controller gains.
- [D] the decoder's graph constraints may absorb what is attributed to the model's reasoning.
- [W] an answer-polarity shift absorbed the intended trait.
This is an analogy of method, not a shared scientific mechanism.

### 1.3 What is **not** shared
There is no evidence connecting memory-orchestration results to language-model decision bias or to weight-space prediction. Any such link would be invention.

## 2. Complementary findings and contradictions

| Pair | Relation |
|---|---|
| [L] orchestrator vs [L] admission programme | Complementary but different abstractions: successor prediction helps on chain-structured traffic (`EXP-ORCH-001`); admission helps on flat synthetic caches. Neither has been tested on the other's workloads. |
| [L] admission dominance vs production-trace work cited in [L]'s own audit (LRU robust) | Open tension. Unresolved by any experiment here. |
| [L] 2026-12-30 audit vs source reports | One factual contradiction (oracle switching, Matrix L12). |
| [D] Exp18/19 "integration" vs [D] answer-only criterion shift | Not strictly contradictory (different conditions), but the shift suggests a prior in the one-shot setting that the scaffold bypasses rather than explains. |
| [W] dose rationale vs Stage 0 audit | The motivating reading was later invalidated (Full audit §2.4). |

## 3. Reusable methods

| Method | Origin | Reuse in |
|---|---|---|
| Claim set with `min` margin and simultaneous intervals | [L] Admission-First | E1; any "beats the baselines" claim |
| Manipulation check before reading the contrast, with smoke set that never enters analysis | [D] Exp17–19 | [W] induction; [L] hardware probes |
| Gate that fails closed when raw outputs are missing | [D] Exp19 v2 | all GPU runs |
| Never gate on the dependent variable | lesson of [D] Exp19 v1 | E1's family floor, [W] G4 should be reviewed for the same pattern |
| Separate bias and discrimination | [W] v2 | [D] |
| Base-capability precondition (**missing** in [W]) | lesson of [W] | [D] (base answer-only d′ is low, about 0.5–0.8) and any trait work |
| Error register that keeps the superseded reading | [W] Stage 0 audit, [L] archive | all |

## 4. Potential research connections (all speculative)
1. Apply the bias/discrimination decomposition to [D]'s recorded decision-step logits (no new compute).
2. If [W] is ever resumed, a trait defined as a threshold shift with verified discrimination would be measurable; then ask whether weights predict the shift. This is a new project design, not a merge.
3. No credible connection from [L] to the other two beyond shared process.

## 5. Process observations across projects
- The same pattern recurs: freeze, fail, diagnose, new version. It preserves honesty but, without public timestamps, outsiders cannot distinguish it from tuning until success.
- Public releases are summaries. Releasing code, generators, keys for **seen** sets and raw predictions would change the audit status of most claims from D to R at little cost.
