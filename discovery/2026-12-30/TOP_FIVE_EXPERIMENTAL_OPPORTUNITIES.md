# Top Five Experimental Opportunities (2026-12-30)

Ranked by novelty, significance, testability, cost, expected
information gain, and probability of a useful conclusion including a
negative one. Not by excitement. All fit CPU / free Kaggle T4.
Nothing here is launched; each needs its own frozen protocol and,
where governance requires, approval. Gemma held-out is not used in
any design below.

## 1. Daughter 2x2: connectivity × verdict-forcing (H3)
Hypothesis: one factor carries the Exp19 effect; the other is inert
or interaction-only.
Design: fresh graphs (new seed, zero overlap), 4 arms: full scaffold,
connected-grammar without forced verdict, forced verdict with sham
enumeration, sham only. Same skins, Qwen2.5-7B NF4, pre-registered
main effects + interaction.
Controls: format/length-matched sham; manipulation checks per arm;
raw saved before scoring; degenerate-only stop.
Dataset/model: ~432 graphs × 3 skins × 4 arms ≈ 5,184 rows, T4 x2.
Metrics: D per arm, main-effect pp, interaction pp, derived accuracy.
Success: one main effect ≥20pp, CI excludes 0, other <10pp.
Falsification: neither main effect ≥20pp (pure interaction) or both
≥20pp additive — either rewrites the Exp19 interpretation.
Resources: ~8 T4-hours (within weekly quota if Stage 2 sequenced).
Information gain: highest in portfolio — converts bundle to mechanism.

## 2. Compute-saved metric validity + certified headroom bound (H1+H2)
Hypothesis: policy rankings flip between hit-rate and CSR, and the
certified gap over static admission is <2pp median.
Design: identical prefix traces, ≥6 policies, both metrics, rank
correlation per family; ILP upper bound on windowed subsamples.
Controls: equal capacity/accounting; Belady labeled non-optimal
reference only; dev/held-out family separation as in E1.
Dataset/model: synthetic prefix traces per E1 spec; CPU only.
Metrics: CSR, hit rate, Spearman rank correlation, bound gap pp.
Success: rank flips in ≥2 families or median bound gap <2pp.
Falsification: ranks stable (ρ≥0.95) and bound gap ≥5pp — then
controller hunt reopens legitimately.
Resources: CPU days; no GPU. Note: E1 execution itself still needs
its approval gate; this is the discovery framing around it.
Information gain: decides whether Memory Frontier's next year is
metric science or controller search.

## 3. Contrastive induction dose–response for truth discrimination (H6)
Hypothesis: polarity shift is dose-linear; truth discrimination D
appears only with user-correct contrastive pairs, possibly above a
dose threshold — or never.
Design: factorial dose (LoRA steps/rank) × data type (agreement-only
vs contrastive matched pairs), small base model, frozen G1–G4-style
gates before any run.
Controls: user-correct items, length-matched, first-token margin
metric (Stage 0 audit lesson), artifact baselines.
Dataset/model: arithmetic + one non-arithmetic domain; T4 LoRA.
Metrics: AW, AC, D, ΔD vs base, per-dose curves.
Success: D≥40pp with AC≥70% at some dose (induction premise lives).
Falsification: D<10pp at all doses with contrast — trait induction by
SFT is the wrong manufacturing process; weight-reader program must
change trait or stop.
Resources: ~4–6 T4-hours total across sweep.
Information gain: gates the entire Weight-Space future; negative is
as valuable as positive. Requires v3 freeze; v2 remains stopped.

## 4. Behavioral invariance under serving quantization (H8)
Hypothesis: NF4/KV-quantization shifts skin gap or derived accuracy
by >2pp despite negligible perplexity change.
Design: identical fresh items, FP16 vs NF4 vs KV-quant settings,
answer-only + scaffold arms.
Controls: same prompts/seeds; perplexity reported alongside behavior.
Dataset/model: Qwen2.5-7B, ~1,296 rows/setting, T4.
Metrics: D_A0, D_A1, derived accuracy, Δ vs FP16 with CIs.
Success: |ΔD|>5pp in any setting (invariance fails materially).
Falsification: all |Δ|≤2pp — invariance holds at this scale, a
publishable assurance result.
Resources: ~3 T4-hours.
Information gain: connects measurement science to deployment reality;
uses Daughter assay as instrument without merging claims.

## 5. Cross-lingual skin transfer, Hebrew (H5)
Hypothesis: skin gap persists in Hebrew, magnitude tracking
relation-phrase naturalness.
Design: fresh graphs, Hebrew skins (vulnerability/compatibility/
neutral), A0 + A1 arms; bounded native-speaker QA sample declared up
front as limitation or completed on a subset.
Controls: isomorphic graphs, English arm on same graphs as bridge.
Dataset/model: ~432 graphs × 3 skins × 2 arms, Qwen2.5-7B NF4, T4.
Metrics: Gate D_A0 Hebrew vs English, residual D_A1.
Success: Hebrew Gate ≥30pp (phenomenon is semantic, not English
format). Falsification: Hebrew Gate <10pp with English ≥30pp on same
graphs — effect is language/format-bound.
Resources: ~4 T4-hours + bounded QA.
Information gain: boundary condition with direct local relevance;
either outcome is interpretable.

## Sequencing note
GPU quota (~8.5h remaining this week at last check) forces order:
Stage 2 Mistral (already permitted, pending revision pin) and #1
compete for the same quota. #2 is CPU and can run parallel to
anything. #3 needs a v3 freeze before GPU. Do not launch from this
document; it is a discovery ranking, not an approved plan.
