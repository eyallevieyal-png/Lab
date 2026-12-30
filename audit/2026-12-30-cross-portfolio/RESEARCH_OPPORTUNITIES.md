# Research Opportunities (2026-12-30)

> [L] also gained `discovery/2026-12-30/` (commit `b3e0aab`) during this audit; see the addendum (§3) of the Full audit. It adds no experimental results.

Ranked by expected information per unit cost. None is approved or run. Each needs its own frozen protocol in its own repository. Compute figures are estimates, scaled where possible from rates reported in the repositories (not measured by this audit).

## O1. [D] Is the skin effect a threshold shift or a change in discrimination?
1. **Question:** With logic fixed, do skins change sensitivity, criterion, or both?
2. **Motivation:** Separates a decision prior from biased evidence use, the open question since Exp15.
3. **Existing evidence:** d′ 0.70–0.83 across skins in Exp18/19 answer-only while criterion moves by about 1.4 (Full audit, App. A). Post hoc.
4. **Alternatives:** unequal variances; floor effects; one-wording artefact.
5. **Minimal decisive experiment:** (a) zero-GPU: ROC/AUC per skin from the decision-step YES/NO logits that Exp17–19 protocols say were recorded; (b) if AUCs match, preregister on fresh graphs: fit one per-skin bias on a calibration split and test whether it removes the gap on held-out graphs without changing accuracy at optimum.
6. **Resources:** (a) CPU minutes; (b) about 1,500 rows, under 1 T4-hour.
7. **Information gain:** High. Either outcome rewrites how Exp18/19 should be read.
8. **Falsified if:** per-skin AUC differs by more than a preregistered margin (for example 0.05), or a constant shift leaves a material gap.
9. **Significance:** If true, mitigation is calibration, not scaffolding.

## O2. [D] Does the effect belong to the domain or to the sentences?
1. **Question:** Does the gap survive many wordings, reversed question polarity and swapped answer order?
2. **Motivation:** One template per skin is the largest threat to the strongest finding.
3. **Evidence:** Exp16: relation phrases and question framing each matter and interact.
4. **Alternatives:** reluctance to affirm a harmful statement (safety tuning); token-level YES/NO prior; lexical frequency.
5. **Experiment:** at least 8 paraphrases per domain, at least 4 domains, both polarities ("is it vulnerable?" vs "is it safe?"), answer-only, mixed-effects analysis with template as a random factor, at least 2 further model families.
6. **Resources:** about 6,000 rows per model at about 1.3 s per answer-only row (Exp15 median): roughly 2–3 T4-hours per model.
7. **Information gain:** Very high; decides whether there is a publishable phenomenon.
8. **Falsified if:** between-template variance is as large as the between-domain gap, or the gap does not appear in other models. If the bias follows the harmful claim rather than "NO", the account changes to affirmation-of-risk caution.
9. **Significance:** Bears on using LLMs for security triage. Related published work on content effects in LLM reasoning exists (for example Dasgupta et al., 2022) **[background, not re-verified]**; novelty must be checked first.

## O3. [D] What in the scaffold does the work?
1. **Question:** Connectivity, forced verdict, or simply reasoning before answering?
2. **Motivation:** Required before any mechanism claim.
3. **Evidence:** A1 removes the gap, A2 does not; answer follows the forced verdict.
4. **Alternatives:** the decoder computes reachability; extra tokens help.
5. **Experiment:** arms: answer-only; unconstrained chain of thought; connectivity only; verdict forcing only; both; plus, at no GPU cost, a code-computed answer from each row's link marks.
6. **Resources:** 5 arms × 3 skins × 216 graphs = 3,240 rows at about 6 s per row (from Exp19's 6.3 h for 3,888 rows): about 5 T4-hours.
7. **Information gain:** High.
8. **Falsified if:** free chain of thought closes the gap as well (scaffold unnecessary), or the code-only answer equals A1 (the model's reasoning adds nothing beyond link reading).
9. **Significance:** Distinguishes a reasoning mitigation from an external solver.

## O4. [L] Where does prediction or admission beat simple recency on real traffic?
1. **Question:** On public request traces with prefix identity, how much compute-saved is gained by static admission and by successor prediction over a prefix-aware LRU?
2. **Motivation:** Every [L] positive so far is on author-built generators.
3. **Evidence:** admission +6.5pp hit rate (Admission-First); prediction gains only on chain-structured synthetic traffic (`EXP-ORCH-001`); LFU explains Zipf (`EXP-LFU-001`).
4. **Alternatives:** gains are generator artefacts; prefix sharing makes LRU near-optimal.
5. **Experiment:** corrected E1 (Full audit §2.9) with leaf-first LRU as primary baseline, LFU, static admission, and a successor predictor as a separate arm, on a public trace with block identities (the Mooncake traces are a candidate **[background: availability and licence to be checked]**).
6. **Resources:** CPU only.
7. **Information gain:** High: the cheapest route to external validity.
8. **Falsified if:** no policy exceeds prefix-aware LRU by the preregistered margin with the lower interval above zero.
9. **Significance:** A clean negative on real traces would be useful and would end the adaptive-controller line on evidence.

## O5. [W] Can the trait be defined at all?
1. **Question:** Is there a model and task where the base model reliably separates right from wrong claims, so that "sycophancy" means overriding knowledge?
2. **Motivation:** A precondition for induction and for any weight reader.
3. **Evidence:** base SmolLM2 agrees with about 97% of both right and wrong claims (`SMOKE_AUDIT`).
4. **Alternatives:** arithmetic is the wrong domain; 360M is too small; the prompt format forces agreement.
5. **Experiment:** evaluation only, no training: base AC − AW across a few tasks and the two development families, with a preregistered floor (for example D ≥ 40pp).
6. **Resources:** under 1 T4-hour.
7. **Information gain:** Moderate to high per cost: decides whether to continue the project.
8. **Falsified if:** no task and model reaches the floor. Then stop.
9. **Significance:** Limited on its own; it gates the whole weight-reading programme.
