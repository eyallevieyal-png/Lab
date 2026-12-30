# Follow-up: Daughter reanalysis and the two E1 statistical problems

2026-12-30. Follows the [cross-portfolio audit](../2026-12-30-cross-portfolio/). **Post hoc analysis of data already seen. No GPU, no new runs, no change to any experiment, frozen protocol, original result or original classification.**

Full tables: [TABLES.md](TABLES.md). Code: [reanalysis.py](reanalysis.py) (`python3 -I reanalysis.py`, standard library only). Input: per-cell recalls published in `daughter-research` at commit `952c9a6`.

## 1. Verdict

| Question | Answer | Status |
|---|---|---|
| Answer-only skin gap: better discrimination or a different willingness to say YES? | **Mainly willingness to say YES** (criterion). | Supported by the point estimates in Exp15, 16, 18, 19; post hoc |
| Is discrimination therefore identical across skins? | **Not shown.** A moderate difference cannot be excluded. | Open |
| Scaffold (A1) against answer-only | **A real gain in the discrimination of the whole system** (model plus decoder). | Supported |
| Sham (A2) against answer-only | Mainly a criterion shift; no discrimination gain. | Supported |
| Does the scaffold make the skins equivalent? | **No.** It equalizes the YES rate, not discrimination. | Supported; not stated in the original summary in these terms |
| Is the gain a property of the model, arising "during evidence integration"? | Cannot be decided from these data. | Open |

## 2. Answer-only: criterion, not (mainly) discrimination

Compatibility minus vulnerability, 95% intervals:

| Experiment | YES rate (pp) | Balanced accuracy (pp) | d′ | criterion c |
|---|---|---|---|---|
| Exp15 | +48.3 | +10.4 [+4.8, +16.1] | +0.20 [−0.20, +0.60] | −1.68 [−1.88, −1.48] |
| Exp18 A0 | +44.2 | +10.9 [+4.4, +17.4] | +0.14 [−0.30, +0.58] | −1.50 [−1.72, −1.28] |
| Exp19 A0 | +42.1 | +7.4 [+0.9, +13.9] | −0.03 [−0.45, +0.39] | −1.38 [−1.59, −1.17] |

- **Balanced accuracy does differ (7–11pp), but this does not by itself show a discrimination difference.** A very reluctant responder loses accuracy at the same d′. Placing both skins at a neutral threshold, the fitted d′ values imply accuracy gaps of only −0.6 to +3.8pp.
- Pooled d′ difference: +0.11 [−0.14, +0.35]. The three runs use the same model, so this is not three independent replications.
- Precision and recall move in opposite directions, as a criterion shift predicts. Exp19 A0: vulnerability precision 79.6%, recall 18.1%; compatibility precision 63.2%, recall 67.6%.
- Neutral against vulnerability shows the same pattern (see TABLES.md).
- No equivalence margin was pre-registered, so no equivalence is claimed.

## 3. The scaffold: a real gain, with two qualifications

| Exp19, A1 minus A0 | Balanced accuracy (pp) | d′ |
|---|---|---|
| vulnerability | +29.6 [+23.9, +35.3] | +1.44 [+0.98, +1.89] |
| compatibility | +31.0 [+26.1, +36.0] | +3.05 [+2.39, +3.72] |
| neutral | +28.5 [+23.4, +33.5] | +2.25 [+1.80, +2.69] |

A criterion shift cannot produce this. **Qualification 1:** in this arm the decoder restricts each next fact to connected ones and forces each chain's verdict from the marks, length and terminal. The gain belongs to the model plus that machinery.

**Qualification 2:** with the scaffold, the YES-rate gap between compatibility and vulnerability is small (+1.9pp in Exp19, not distinguishable from zero), but discrimination differs:

| Compatibility minus vulnerability, scaffold arm | Balanced accuracy (pp) | d′ |
|---|---|---|
| Exp18 structured | +9.5 [+5.7, +13.2] | +1.33 [+0.78, +1.88] |
| Exp19 A1 | +8.8 [+5.0, +12.6] | +1.58 [+0.90, +2.27] |

The +8.8pp is the fidelity gap the original report already recorded (S1). The new point is that "residual skin gap negligible" refers to the YES rate only. Cells near ceiling make d′ less stable there; the accuracy difference does not depend on that model.

## 4. What this means for the original conclusions

The original results, gates and classifications (`INTEGRATION-DOMINANT`, `INTEGRATION-CONNECTIVITY`) **stand as recorded**, and the thesis is not rewritten on the strength of a post hoc computation. Proposed wording to add beside them, for the project owner to accept or reject:

> Post hoc note (2026-12-30): in the answer-only condition the skin gap in YES rate reflects mainly a shift in decision criterion. The scaffold's effect was measured on the model together with a constraining decoder, and it removes the YES-rate gap but not the difference in discrimination between skins. These data do not locate the bias in evidence integration.

## 5. Limits

- Counts were rebuilt from published proportions. Per-graph pairing between skins and arms is unavailable, so intervals treat cells as independent. This is likely conservative, not guaranteed.
- d′ and c assume an equal-variance Gaussian model, with a log-linear correction (values differ from the uncorrected ones in the audit by about 0.02, and by up to 0.15 near ceiling).
- Intervals are per comparison, without multiplicity adjustment. The criterion differences would survive any reasonable adjustment; the d′ differences in answer-only include zero either way.
- One model, one wording per skin.

**What would settle the open points (no GPU):** the raw prediction files with the decision-step YES/NO logits, which the protocols say were recorded. With them: ROC and AUC per skin (no equal-variance assumption) and paired per-graph intervals. These files are not in the public repository. For Exp19 their hashes are listed in `exp19/EXP19_V2_STAGE1_RESULTS.md`, so copies can be verified. A plan written before opening them should fix the equivalence margin.

## 6. E1: the two statistical problems

E1 has not been run. The frozen files were not edited.

### 6.1 The power statement

Gate B (and criterion A) require the **point estimate** to reach the threshold. If the true effect equals the threshold, the estimate falls above or below it with equal chance, so the pass probability is **0.50** at every σ.

For 80% power with n = 48 the true effect must be `gate + 0.84·σ/√48`:

| σ (pp) | A (gate +1pp) | B (gate +2pp, pooled criterion only) |
|---|---|---|
| 1 | 1.12 | 2.12 |
| 2 | 1.24 | 2.24 |
| 3 | 1.36 | 2.36 |

**Assessment:** the sentence "powered … provided true effects are at gate size" is wrong, but the practical shortfall is small (0.12–0.36pp). The audit rated this High; that was too strong. The decision rule itself is a legitimate materiality rule. Fix: state the table above in an amendment.

### 6.2 The family floor

B fails if any of six families has a point estimate below −1pp (n = 8 each). The probability that noise alone breaches it, **for families whose true effect is zero**:

| σ (pp) | one such family | two | all six | seeds per family for ≤5% with all six |
|---|---|---|---|---|
| 1 | 0.2% | 0.5% | 1.4% | 6 |
| 2 | 7.9% | 15% | 39% | 23 |
| 3 | 17% | 32% | 68% | 52 |

The condition matters: if every family truly gains +2pp, a breach is very unlikely. The risk is real only if some families gain little or nothing. The audit's "39% at σ=2" holds only when all six have zero effect.

Options, to be chosen before any held-out data exists:

| Option | Effect | Cost |
|---|---|---|
| A. Measure σ on development families, then set the number of seeds from the table | Keeps the rule; controls false failure | Up to about 6.5 times more CPU simulation at σ=3 |
| B. Flag a family only if its one-sided 95% upper bound is below −1pp (n = 8) | Few false failures | Weak protection: detects a true −2pp family with probability 88% / 41% / 24% at σ = 1 / 2 / 3 |
| C. Keep the rule and describe it as a conservative veto, with these probabilities stated | No change | Accepts false failures |

**Recommendation: A**, since the protocol already measures on development families before approval and the run needs no GPU.
