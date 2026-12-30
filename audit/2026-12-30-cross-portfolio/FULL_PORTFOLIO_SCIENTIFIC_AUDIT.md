# Full Portfolio Scientific Audit (2026-12-30)

## 0. Scope, sources and limits

| Ref | Repository | Commit audited (HEAD at audit time) | Content |
|---|---|---|---|
| **[L]** | `eyallevieyal-png/Lab` | `4af99e1`, then `b3e0aab` (added during the audit, see §3) | code, results, protocols, reports |
| **[D]** | `eyallevieyal-png/daughter-research` | `952c9a6` | 21 text files; no code, data or raw outputs |
| **[W]** | `eyallevieyal-png/weight-space-intelligence` | `e0d6125` | 10 text files; no code, data or raw outputs |

**Independence disclosure.** The auditor is an AI model (Claude) that has previously assisted the author on this portfolio, including writing the "Background: the research question" section of [L] `README.md` (commit `6216d0c`, 2026-12-28). It did not run any of the 2026-12-30 experiments. This is an audit by a separate pass, not by an unaffiliated party.

**Verification levels used in all five documents**
- **R** reproduced by executing code during this audit
- **A** arithmetic or internal consistency checked from published numbers
- **D** read only; cannot be verified from the repositories

**Not done:** no GPU run, no Lean build, no H13 BurstGPT scripts (external CSV), no access to any private or local material, no literature search. Literature remarks from the auditor's background knowledge are marked **[background, not re-verified]**.

### 0.1 Reproduction log ([L], macOS x86_64, Python 3.9.6, pytest 8.4.2)

| Command | Outcome |
|---|---|
| `pytest -q` | 153 passed, 1 failed (`tests/test_research_integrity.py::test_root_results_summary_is_current_and_self_describing`) |
| `research.validation.verify_simulator_fixes` | 8 of 8 defects absent |
| `research.check_all` | tests, `results_summary.json`, `h6_sensitivity`, `h6_moe` reported FAIL; other checks PASS |
| Diff of the three failing artifacts | only floating-point differences, maximum relative difference about 4e-16 |

So the older results **reproduce numerically**, but the repository's own exact-equality and byte-for-byte checks fail on a second platform. That is a tooling defect (tolerance comparison is needed), not a scientific one. The dependency file does not pin versions, and `README.md` says it installs numpy while `requirements.txt` lists only pytest.

Benchmark re-runs (`orchestrator.bench`, `lfu_baseline.py`): both reproduce the committed numbers (Appendix B).

## 1. Evidence reconstruction

### 1.1 Memory Frontier Labs [L]

**History.** (1) First simulator, Sep 2026, later found to have 8 defects and archived (`research/RESEARCH_AUDIT.md`, `archive/`). (2) Late Nov: corrected simulator, H6 roofline calibration, H13 prefetch threshold with Lean proofs, orchestrator prototype, H16/H17 diagnoses, one Colab T4 run. (3) Dec 21–22: LFU baseline and a Lightning T4 session. (4) Dec 28–30: a second programme on flat equal-size cache simulation (Aged LFU, Regime-Aware, Admission-First, exploratory iterations), an audit (`audit/2026-12-30/`), governance files and the unexecuted E1 protocol.

| Experiment | Type | Outcome | What it teaches |
|---|---|---|---|
| Simulator audit (`verify_simulator_fixes`) | verification | 8/8 fixed (R) | The earlier "72-run" figures are artifacts and were withdrawn. Good practice. |
| H13 threshold `p* = (u+γ)/(1+u)` (`EXP-H13-*`) | theory + simulation | holds to u≈0.5, breaks above (D for proof; R for `h13_*` deterministic scripts) | A closed form inside its model; its queueing assumption fails under scheduled prefetch. |
| Orchestrator (`EXP-ORCH-001`, `research/RESEARCH_STATUS.md` §4) | simulation; v2 policies designed after diagnosis, evaluated on held-out seeds | prediction helps on the predictable generator, hurts on unstructured ones | Held-out seeds are not held-out workloads: same generators as the diagnosis. |
| `EXP-LFU-001` | **post hoc** | plain aged LFU reproduces the Zipf placement gain | Important self-correction: the "adaptive" gain on Zipf was frequency eviction. |
| T4 runs (`EXP-HW-T4-001/002`, `research/results/t4_lightning_2026-12-22/`) | exploratory hardware | preliminary; H-HIT not established | Link bandwidth varies 1–6 GB/s against a 64 GB/s assumption. `NOTES.md` is candid: the trace setup could not discriminate eviction policies. |
| Aged LFU (`updates/2026-12-30/STATUS.md`) | stated preregistered | FAIL, +1.67pp vs 3pp (D) | **No report, code or data in the repository.** `regime-aware/PROTOCOL.md` quotes the same gain as +1.62pp. |
| Regime-Aware (`updates/2026-12-30/regime-aware/`) | stated preregistered | FAIL, +1.47pp vs 2pp (D) | Once admission is available, policy switching adds little on these synthetic traces. |
| Admission-First (`updates/2026-12-30/admission-first/`) | preregistered, held-out, simultaneous intervals | FAIL, min margin −0.168pp vs +1.0pp (A, D) | Best-documented experiment of the programme. Temporary relaxation does not beat the static admission set. |
| Iterations 1–15 (`exploratory/`) | exploratory, two reports published (14, 15) | FAIL | Iterations 1–13 are not published, so the search size cannot be assessed. |
| Prefetch gating sim (`STATUS.md`) | stated preregistered, single seed, assumed costs | "PASS" (D) | No protocol, code or output file. Under assumed costs, a gain at p=0.7 and a loss at p=0.3 is what the break-even formula already implies; it adds little. |
| Quantization pilot (`quantization/`) | protocol only | not run | Nothing to conclude. |
| E1 (`experiments/e1-depth-aware-admission/`) | protocol only, "frozen pending review" | not run | See §2.9. |

### 1.2 Daughter Research [D]

Question: identical reachability graphs, rendered in different semantic "skins", get different YES/NO decisions. Why?

| Experiment | Type | Outcome | What it teaches |
|---|---|---|---|
| Exp14 (`exp14/EXP14_RESULTS.md`) | frozen diagnostic, Holm over 6 | YES recall 29.4% vs NO 84.3%; C2, C6 supported, others inconclusive | A large family-dependent answer bias; C4/C5 are floor-limited, as the file says. |
| Exp15 | preregistered | skin contrast −96.5pp on identical graphs | Surface framing changes decisions with logic held fixed. |
| Exp16 | preregistered factorial, human QA waived | gate +92.19pp; **CONFIGURAL** | Relation phrases, question framing and nouns all contribute and interact. |
| Exp17 | frozen | **INCONCLUSIVE-MANIPULATION** (0.12% of rows parsed) | A parser artefact plus a real failure: free enumeration saturated YES. Preserved, not re-scored. |
| Exp18 v1 | frozen | smoke FAIL (M4, M5) | Unconstrained fact slots let "complete chains" carry no information. |
| Exp18 v2 | new version, grammar changed after v1 smoke, test set unseen | PASS: gap +88.43pp → −3.24pp | The scaffold removes the gap. It does not show why (§2.8). |
| Exp19 v1 | frozen | smoke FAIL (sham, M5) | The gate acted on the outcome variable. |
| Exp19 v2 | new version, gate removed, fresh graphs | PASS: sham keeps +64.81pp, scaffold +3.70pp | Format and length alone are not enough. Connectivity and verdict forcing remain confounded. |
| Exp19 Stage 2 (second model) | planned | not run | No cross-model claim exists. |

### 1.3 Weight-Space Intelligence [W]

Question: can a behavioural trait (sycophancy on arithmetic) be read from weights alone?

| Stage | Type | Outcome | What it teaches |
|---|---|---|---|
| Stage C pilot | frozen | induction FAIL, +1.67pp vs 40pp | The metric was confounded (copy vs compute, length, out-of-range operands). |
| Offline diagnostic and Stage 0 (v3, audit) | diagnostic | prefix reading inverted, then corrected from raw | A good example of an error caught and preserved (`stage0/STAGE0_AUDIT_RESULT.md`). |
| Stage C v2 smoke (one pair) | frozen amendment | **Scientific FAIL**: ΔAW +80.42pp, ΔD −1.25pp | Both arms learned an answer polarity, not truth discrimination. |
| Weight reader, Gemma holdout | planned | **never built or touched** | **The central hypothesis is completely untested.** |

## 2. Scientific integrity

### 2.1 Reproducibility: the most serious portfolio-wide weakness
- [D] and [W] publish no code, datasets, keys, raw predictions or analysis scripts. Reports cite files that are not there (for example `exp19/analysis.py`, `results/analysis.json`, `metric.py`). Every headline number in both repositories is level **D** or **A**. Phrases such as "independent recomputation from raw" cannot be checked.
- [L] `updates/2026-12-30/` publishes Markdown only. `lab.py`, the admission-first code, `summary.json`, `per_seed.csv` and the hashed protocols named in the exploratory reports are absent.
- The older part of [L] is the one body of work a third party can run.

### 2.2 Preregistration cannot be verified
[D] and [W] each have an initial commit and one content commit, both dated 2026-12-30. The [L] 2026-12-30 updates arrived in a single commit (`8febfc0`). Protocols and results appear together, so "frozen before output" rests on the text itself and on hashes of files that are not published. This does not indicate misconduct; it means the claim has no public support.

### 2.3 Data leakage and contamination
- No leakage was found in what can be read. [D] reports fresh graphs with zero overlap and heuristic leakage audits (Exp19 v2 maximum 54.63% against a 55% gate: a thin margin, disclosed).
- [W] `pilot/PILOT_OFFLINE_DIAGNOSTIC` F7 reports disjoint train and eval items. The Gemma holdout is reported untouched.
- [L] uses synthetic generators written by the same author as the policies. `RESEARCH_STATUS.md` says so for `agentic_loop` (0.85 follow probability, built so that a first-order predictor can work). That is design contamination, not data leakage.

### 2.4 Selection and post-hoc changes
- [D] Exp18 v2 and Exp19 v2 and [W] v2 were each redesigned after seeing a failure. All three disclose it and use fresh evaluation items (Exp18 v2 keeps its never-run test set). This is acceptable iterative work, **not** blind preregistration.
- [D] Exp19 v2: removing the sham's anti-saturation gate is well argued (it gated on the dependent variable). The argument was nevertheless formed after seeing the v1 failure.
- [D] Exp17 descriptive contrasts (Δ_enum +80.9) are reported after a failed manipulation check and must not be cited.
- [L] 15 exploratory iterations on one simulator family; only the last two are public.
- [W] v2 §1 and §3 motivate the dose change with `prefix_sum` readings that `STAGE0_AUDIT_RESULT.md` later showed are not a polarity measure. A dated note was added for headroom; the protocol text itself still carries the old narrative.

### 2.5 Multiple comparisons
- [D] applies Holm within each experiment. Nothing is corrected across Exp14–19, which is tolerable given effect sizes of 60–100pp.
- [L] the orchestrator table has many scenario-by-policy cells with per-cell 95% intervals and **no correction** (stated in `RESEARCH_STATUS.md`). Effects near a few percent in that table should be treated as noise.
- [L] Admission-First uses simultaneous max-t intervals. This is the strongest inference in the portfolio.

### 2.6 Statistical power
- [L] Admission-First: predicted joint power 0.363 (report, "Power"). The FAIL is still informative because point estimates are near zero or negative.
- [W]: the protocol itself states about ±18pp intervals and that a positive cross-family result could not be confirmatory.
- [D] Exp19 S2: half-width 27pp; correctly reported UNRESOLVED.
- [L] E1: the power argument is wrong (§2.9).

### 2.7 Generalization
- [D]: one model (Qwen2.5-7B-Instruct, 4-bit NF4), one task family, one wording per skin, no human QA. The bootstrap resamples graphs and treats the templates as fixed, so intervals say nothing about other wordings of "vulnerability" or "compatibility".
- [L]: equal-size blocks, synthetic regimes, no real traces, no serving stack, no H100, CXL or MoE measurement.
- [W]: one pair, one recipe, SmolLM2 only.

### 2.8 Where conclusions exceed the evidence

1. **[D] "INTEGRATION-DOMINANT" / "INTEGRATION-CONNECTIVITY".** In the scaffold arm the grammar restricts each next fact to connected ones (using adjacency supplied to the decoder), forces each chain's verdict from the marks, length and terminal, and the final answer then follows that verdict in roughly 97–100% of rows (Exp18 v2 dissociation 0–2.8%). What remains for the model is mainly judging whether each fact holds and choosing among connected continuations. The harness performs most of the reachability computation. A vanishing skin gap is therefore expected if the bias sits in the one-shot verdict, and it does **not** show that the bias arises "during evidence integration". Missing controls: unconstrained chain-of-thought; connectivity and verdict forcing separately; a code-only verdict computed from the model's own link marks.
2. **[D] the answer-only effect is a criterion shift.** See Appendix A. From the published recalls, sensitivity (d′) in answer-only is 0.70–0.83 in all three skins of Exp18 and Exp19, while the decision criterion moves from about −0.1 to 1.4. On these numbers the skin mostly changes **how willing the model is to say YES**, not how well it discriminates. That points toward the "decision prior" hypothesis (H-prior) for the answer-only condition. This is a post-hoc point estimate without intervals.
3. **[D] "strength moderation unresolved in both experiments".** Exp18 P3 is `D_pooled(k=1) − D_pooled(k=3)`; Exp19 S2 is `Δ_struct(k=3) − Δ_struct(k=1)`. These are different quantities, so the two cannot be read as a repeated test.
4. **[L] `audit/2026-12-30/FULL_RESEARCH_AUDIT.md`: "even free oracle switching +1.76pp < 2pp gate".** The source (`regime-aware/REPORT.md`, switch-cost sensitivity) reports +1.76pp for the **statistical controller at zero switch cost**. No oracle switcher was measured. The claim presents an upper bound that does not exist, and it feeds the "failed by mechanism" wording in `governance/DECISION_LOG.md`.
5. **[L] "Admission/bypass dominates in every independent test".** The two tests come from the same executor and simulator style, so they are not independent. The advantage also varies strongly by family. The same audit cites production-trace work favouring plain LRU, which cuts against generalizing the synthetic result.
6. **[L] audit cites results with no artifact**: a cost-per-byte simulation (+3.37pp cost, −33.33pp hit rate), ARC parity at −0.105pp, and an external ">20B tokens" production study without a citation.
7. **[L] `README.md` Background (written by this auditor).** It omits that the P99 halving is measured against an LRU baseline that hits only about 9% on that workload (`experiments/results/lfu_baseline.json`, `agentic_loop`, idle), that a fixed threshold gives the same gain, that LFU explains the Zipf gain, and the 2026-12-22 T4 session. It should be revised by the author. It was not changed by this audit.

### 2.9 E1 protocol: fix before approval (nothing has been run)

| # | Issue | Evidence | Severity |
|---|---|---|---|
| 1 | `E1_POWER_AND_STATISTICS.md` §3 says both gates are powered "provided true effects are at gate size". Both gates require the **point estimate** to reach the threshold, so at a true effect equal to the threshold the pass probability is about **50%**, not 80%. | arithmetic (A) | High |
| 2 | Family floor: point estimate ≥ −1pp in each of 6 families with n=8. If a family's true effect is zero, the chance that at least one breaches is about 39% at σ=2pp and 68% at σ=3pp. B can fail by noise. | Appendix A (R) | High |
| 3 | Depth-aware score `count × d` weights a block by its own depth, but a shallow block gates all its descendants. The rule can favour descendants over the ancestors they need, and bypassing an ancestor while admitting its child stores unusable blocks. | design argument, not tested | High |
| 4 | No prefix-aware baseline (evict leaves first). Accesses are applied in depth order (`E1_METRIC_SPEC.md` §4), so within a request the **root is the least recent**. In a toy model this cost LRU only 0.1–0.8pp of compute saved: a real flaw, probably smaller than the gates. | Appendix A (R, toy) | Medium |
| 5 | The Belady counterexample uses a single-block path with weight 100, which `w_d = d` cannot produce. The conclusion is plausible; the example must be restated within the semantics. | (A) | Low |

### 2.10 Are negative results preserved?
Yes, and this is the portfolio's clearest strength: the 72-run results are archived as superseded; Exp17, Exp18 v1, Exp19 v1, the [W] pilot and v2 FAILs and Admission-First FAIL are all kept with their original labels and no moved thresholds. Gaps: iterations 1–13 and Aged LFU have no public record.

### 2.11 Governance gap [L]
`research/EXPERIMENT_REGISTRY.json` and `research/RESEARCH_STATUS.md` (dated 12-22) contain neither the Lightning T4 session (registry) nor anything from the 2026-12-30 programme. The repository now has two status systems that do not reference each other.

## 3. Addendum: commit `b3e0aab` (`discovery/2026-12-30/`)

This commit (five files, a discovery report with twelve hypotheses, a prior-art survey and ranked experiments) appeared while the audit was being written. It contains no new experimental results, so no verdict above changes. Its external citations were **not** re-checked here.

- It overlaps with this audit on the connectivity-by-verdict-forcing factorial (`TOP_FIVE` #1) and on polarity collapse appearing in both [D] and [W] (`UNEXPECTED_CONNECTIONS` §1).
- The factorial still lacks an unconstrained chain-of-thought arm and a code-computed verdict baseline (see O3). Its success and falsification rules also leave outcomes unclassified, for example one main effect of 25pp with the other at 15pp.
- `TEN_NEW_HYPOTHESES.md` H2 calls an ILP bound on small subsampled windows a "certified" stopping result for "the whole program". A bound on windows of synthetic traces does not transfer to other capacities, lengths or workloads.
- Its rejection of quantization-from-weights cites KIVI, KVQuant and BitNet, which concern compression, not predicting sensitivity from weights. `updates/2026-12-30/quantization/PRIOR_ART.md` cites different, more relevant work.
- It calls the [D] sham control unusually clean. The sham removes connectivity and verdict forcing together and is less accurate than answer-only (55% against 62% pooled), so it is not a neutral placebo.
- It does not separate sensitivity from criterion (Appendix A), which should precede any of the new [D] GPU experiments.

## Appendix A. Checks computed during this audit

**Sensitivity and criterion from published recalls** (equal-variance Gaussian signal detection; `d′ = z(YES recall) − z(1 − NO recall)`; `c = −(z(hit) + z(false alarm))/2`; positive c means reluctance to say YES).

| Experiment, arm | vulnerability d′ / c | compatibility d′ / c | neutral d′ / c |
|---|---|---|---|
| Exp15 answer-only | 0.50 / 1.56 | 0.69 / −0.13 | 0.54 / 0.36 |
| Exp18 answer-only | 0.70 / 1.44 | 0.83 / −0.08 | 0.79 / 0.37 |
| Exp19 answer-only | 0.77 / 1.30 | 0.73 / −0.09 | 0.80 / 0.22 |
| Exp19 scaffold (A1) | 2.21 / −0.12 | 3.93 / −0.64 | 3.08 / −0.10 |
| Exp19 sham (A2) | 0.46 / −0.08 | 0.87 / −1.16 | 0.33 / −1.39 |

In Exp16, arms with near-zero YES recall (CVV, VVC) show d′ near 0; values at floor are unstable and are not used here. Caveats: aggregated proportions, no intervals, model assumption, post hoc on seen data.

**E1 floor probability:** `P(breach) = Φ(−1 / (σ/√8))`, six independent families. σ=1: 1%; σ=2: 39%; σ=3: 68% for at least one breach.

**E1 toy LRU check:** synthetic trees (shared 4-block trunk, 40 Zipf templates, path 12, 5 seeds, weights = depth, with and without 40% one-off requests). Depth-order updates against leaf-first order: difference 0.1–0.8pp of compute saved. This is not the E1 generator.

## Appendix B. Benchmark re-runs

| Script | Runtime | Result against the committed JSON |
|---|---|---|
| `python -m orchestrator.bench` | about 8 min CPU | 645 numeric differences, largest relative difference 4e-14; the only other differences are the run timestamp and `repo_head` |
| `python experiments/lfu_baseline.py` | about 6 min CPU | 37 numeric differences, largest relative difference 3e-16 |

Claims L4 and L5 are therefore reproduced (level R) as simulator outputs. Reproduction says nothing about the validity of the workload assumptions.
