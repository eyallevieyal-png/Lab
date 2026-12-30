# Independent Research Director Verdict (2026-12-30)

> [L] also gained `discovery/2026-12-30/` (commit `b3e0aab`) during this audit; see the addendum (§3) of the Full audit. It adds no experimental results.

Scope: [L] `4af99e1`, [D] `952c9a6`, [W] `e0d6125`. The auditor is an AI model that has previously assisted the author (see the Full audit §0).

## Bottom line
The discipline is real: frozen thresholds, failures kept, errors corrected in the open. The evidence is much narrower than the labels suggest, and most of the recent evidence cannot be checked by anyone outside. There is **no publication-ready finding today**.

## Strongest scientifically supported finding
**[D]: identical logic in different semantic wording produces very different YES/NO decisions** in Qwen2.5-7B-Instruct (skin gap 84–96pp: Exp15, Exp16, Exp18 v2, Exp19 v2, on fresh graphs each time). Limits: one model, one wording per skin, no code or raw data published. These are repetitions within one setup, not independent replications.

Strongest finding a third party can **run today**: the [L] simulator audit and the attribution of the Zipf placement gain to frequency eviction (`EXP-LFU-001`), inside that simulator.

## Most important unresolved question
Is the [D] effect about **what the model can infer** or **how readily it says YES**? The published recalls suggest the latter for answer-only (Full audit, App. A). This can be checked on existing logits without a GPU.

## Most serious methodological weakness
**The public record cannot support the claims.** No code, data or raw outputs for [D], [W] and the [L] 2026-12-30 programme, and commit history that cannot show that protocols preceded results. Second: in [D], a mechanism conclusion drawn from a manipulation in which the decoder does much of the solving.

## Most promising direction
[D], in this order: logit analysis (O1), then template and model generalization (O2), then the scaffold factorial (O3). Do **not** run Stage 2 as currently designed first: it would replicate the confounded scaffold on a second model while the template question stays open.

## Stop or deprioritize
- **Stop:** further controllers and margin/age rules on flat synthetic caches ([L] iterations; already halted).
- **Stop:** any scale-up of [W] (54 checkpoints, reader, Gemma) until the base model passes a discrimination precondition (O5).
- **Deprioritize:** the quantization pilot.
- **Hold:** E1 until the power statement, family floor, depth score and baselines are fixed.

## Is anything potentially publication-worthy?
- **[D] skin effect: potentially**, after the evidence below. Content effects in LLM reasoning are already studied **[background, not re-verified]**, so novelty is not established.
- **[L]:** a methods or negative-results note on the simulator audit is possible; it is not a research finding about hardware or serving.
- **[W]:** no.

## Evidence required before claiming it
1. Code, generators, seen keys and raw predictions released.
2. Protocol hashes published (commit or external timestamp) **before** outputs.
3. At least 8 wordings per domain, analysed with wording as a random factor.
4. At least 3 model families.
5. Sensitivity and criterion reported with intervals, on fresh data.
6. Unconstrained chain-of-thought control for any mitigation claim.
7. Human check that skins are equivalent.
8. A literature review establishing what is new.

## Actions for the author, in order
1. Correct the "oracle switching" sentence in `audit/2026-12-30/FULL_RESEARCH_AUDIT.md` by adding a dated erratum.
2. Publish code and raw outputs.
3. Revise the E1 protocol before approving it.
4. Revise the [L] README Background section (Full audit §2.8 item 7).
5. Run O1.

This audit changed no experiment, result, protocol or status file. It only adds the five documents in this directory.
