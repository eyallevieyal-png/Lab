# Evidence and Claims Matrix (2026-12-30)

References: **[L]** Lab `4af99e1` · **[D]** daughter-research `952c9a6` · **[W]** weight-space-intelligence `e0d6125`.
Verification: **R** reproduced by the auditor · **A** arithmetic checked · **D** read only.
Verdicts: **Supported** · **Limited** (holds only as narrowly stated) · **Overstated** · **Unverifiable** · **Incorrect** · **Untested**.
Type: **C** confirmatory (criteria stated in advance, as claimed by the repo) · **E** exploratory or post hoc.

| ID | Claim | Source (file, experiment, result) | Type | Ver. | Verdict |
|---|---|---|---|---|---|
| L1 | First simulator had 8 defects; its results are superseded | [L] `research/RESEARCH_AUDIT.md`; `verify_simulator_fixes` 8/8 | E | R | Supported |
| L2 | Older committed results regenerate | [L] `research/check_all.py` | — | R | Limited: numerically yes (≤4e-16), exact-match checks fail |
| L3 | Break-even accuracy `(u+γ)/(1+u)` matches queueing simulation up to u≈0.5 | [L] `EXP-H13-*`, `h13_*` results | C/E | R (sim), D (proof) | Limited to the model |
| L4 | Prediction halves P99 on a predictable workload, can double it otherwise | [L] `RESEARCH_STATUS.md` §4, `EXP-ORCH-001` | C on held-out seeds | R | Limited: author-built generator, weak LRU baseline, static rule does as well |
| L5 | Zipf placement gain is frequency eviction, not prediction | [L] `EXP-LFU-001`, `lfu_baseline.json` | E | R | Supported in this simulator |
| L6 | Load-aware gate wins in a narrow regime | [L] `EXP-H17-SWEEP-001/002` | C/E | D | Limited: overloaded link, transient values, as the file states |
| L7 | Memory-bound decode vs compute-bound prefill | [L] `EXP-H6-CAL-001` | E | R | Limited: first-order calculation from specifications |
| L8 | T4: roofline about 1.4x optimistic; link 1–6 GB/s | [L] `EXP-HW-T4-001`, `t4_lightning_2026-12-22/NOTES.md` | E | D | Limited: preliminary, two hosts |
| L9 | Per-workload cache-hit behaviour on vLLM | same, `NOTES.md` caveat 2 | E | D | Untested (repo says so) |
| L10 | Aged LFU FAIL, +1.67pp | [L] `updates/2026-12-30/STATUS.md` | C | D | Unverifiable: no report or code; +1.62pp elsewhere |
| L11 | Regime-Aware FAIL, +1.47pp | [L] `regime-aware/REPORT.md` | C | A | Unverifiable code; numbers consistent |
| L12 | "Even free oracle switching +1.76pp" | [L] `audit/2026-12-30/FULL_RESEARCH_AUDIT.md` | — | A | **Incorrect**: it is the statistical controller at zero switch cost |
| L13 | Admission-First FAIL, min margin −0.168pp | [L] `admission-first/REPORT.md` | C | A | Supported as reported; code absent |
| L14 | Admission is worth about +6.5pp over LRU | same: 63.72 vs 57.22 | C (not a gated claim) | A | Limited: synthetic equal-size blocks, family-dependent |
| L15 | Admission "dominates in every independent test" | [L] `FULL_RESEARCH_AUDIT.md` §A | E | D | Overstated |
| L16 | Prefetch gating PASS, −43.1% cost | [L] `STATUS.md` | C (stated) | D | Unverifiable; assumed costs, one seed |
| L17 | E1 gates are adequately powered | [L] `E1_POWER_AND_STATISTICS.md` §3 | design | A | **Incorrect** for effects equal to the gate |
| L18 | Quantization sensitivity from weights is already answered | [L] `quantization/PRIOR_ART.md` | E | D | Not assessed (no literature search) |
| L19 | An ILP bound on subsampled windows would settle whether to stop the controller line | [L] `discovery/2026-12-30/TEN_NEW_HYPOTHESES.md` H2 (commit `b3e0aab`) | proposal | — | Overstated: does not transfer beyond the windows bounded |
| D1 | Semantic skin changes YES/NO decisions on identical graphs | [D] Exp15 −96.5pp; Exp16 gate +92.19; Exp18 +88.43; Exp19 +84.26 | C | A | Supported for one model and one wording per skin; unverifiable publicly |
| D2 | The effect is configural across nouns, relations, question | [D] Exp16 NQ +17.97, VQ +21.35 | C | A | Limited: human QA waived |
| D3 | The answer-only effect is mainly a threshold shift | [D] recalls of Exp15/18/19, Full audit App. A | **E, this audit** | A | Speculative but indicated; needs intervals and fresh data |
| D4 | Connected scaffold removes the gap | [D] Exp18 v2 −3.24pp; Exp19 A1 +3.70pp | C | A | Supported as an engineering observation |
| D5 | Therefore the bias acts during evidence integration | [D] Exp18 v2 classification | C (classification rule) | — | **Overstated**: the decoder does much of the computation |
| D6 | Enumeration format alone does not remove the gap | [D] Exp19 v2 A2 +64.81pp | C | A | Limited: sham also changes behaviour (accuracy 55% vs 62% answer-only) |
| D7 | Connectivity is the active ingredient | [D] Exp19 v2 label | C | — | Overstated: connectivity and verdict forcing confounded (report body says so) |
| D8 | A fidelity gap remains under the scaffold | [D] Exp19 S1 +8.80pp | C | A | Supported (same limits as D1) |
| D9 | Strength moderation unresolved in both experiments | [D] `SUMMARY_EXP18_EXP19.md` | C | A | Limited: the two estimands differ |
| D10 | Generalizes to other model families | [D] Stage 2 | — | — | Untested |
| W1 | v1 induction failed, +1.67pp vs 40pp | [W] `pilot/PILOT_ANALYSIS` | C | A | Supported |
| W2 | v1 metric was confounded | [W] offline diagnostic F2–F4 | E | D | Supported by argument; relative weights unknown |
| W3 | v2 induced a polarity shift, not truth discrimination | [W] `SMOKE_AUDIT`: AW 19.6/100, AC 18.3/100 | C | A | Supported for one pair and recipe |
| W4 | SmolLM2-360M can discriminate right from wrong sums enough to define sycophancy | implicit in v2 design; base AW 97.9, AC 97.1 | — | A | **Not supported**: base D = −0.8pp |
| W5 | Behaviour can be predicted from weights | [W] README | — | — | Untested |
| W6 | Gemma holdout is clean | [W] `MANIFEST.md`, protocol §1 | — | D | Unverifiable, no contrary evidence |
| P1 | Protocols were frozen before results | all three | — | D | Unverifiable from public history |
