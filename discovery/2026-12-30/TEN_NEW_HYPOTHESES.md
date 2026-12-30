# Twelve New Hypotheses (2026-12-30)

Each: why interesting / what is known / strongest competing
explanation / what would disprove it / measurability with our
resources (CPU, free Kaggle T4, no card, no employer hardware) /
small decisive experiment / path to contribution. Speculative ideas
are not findings. Rejected ideas are listed explicitly at the end.

## H1. Metric choice reverses admission-policy rankings (Memory Frontier)
Interesting: if hit-rate and compute-saved rank policies differently,
a decade of cache results is metric-relative. Known: E1 protocol
separates estimands A/B; literature has no canonical compute-saved
metric. Competing: rankings are stable, only magnitudes shrink.
Disprove: rank correlation ≥0.95 across ≥6 policies on prefix traces.
Measurable: CPU simulation, days. Decisive: run LRU, static admission,
ARC, S3-FIFO-style, depth-aware, oracle-reference on identical traces,
report both metrics + rank flips per family. Contribution: a metric
validity result the field currently assumes away.

## H2. The remaining headroom over static admission is bounded and small (Memory Frontier)
Interesting: our adaptive failures may reflect a low ceiling, not weak
controllers. Known: oracle timing failed; Belady is non-optimal under
CSR (E1 counterexample). Competing: a smarter controller finds >2pp.
Disprove: certified ILP upper bound on subsampled traces exceeds
static admission by ≥5pp CSR. Measurable: CPU, ILP on small windows.
Decisive: compute bound gap distribution; if median gap <2pp, close
the controller hunt permanently. Contribution: a stopping theorem for
the whole program — negative but decisive.

## H3. Connectivity and verdict-forcing are separable, and only one carries Exp19 (Daughter)
Interesting: Exp19's bundle confound is the main limit on its claim.
Known: sham +64.81pp gap, full scaffold +3.70pp residual. Competing:
both factors needed (interaction only). Disprove: 2x2 factorial
(connected grammar ±, forced verdict ±) shows neither main effect
≥20pp. Measurable: one T4 run, fresh graphs, ~6h. Decisive: the 2x2
itself with pre-registered main-effect/interaction estimands.
Contribution: turns a bundle effect into a mechanism claim.

## H4. The residual fidelity gap is positional, not semantic (Daughter)
Interesting: S1 gap +8.80pp persists after bias removal; exact
chain-set only ~35%. Known: derived accuracy vulnerability 86.6% vs
compatibility 95.4%. Competing: vulnerability semantics genuinely
harder. Disprove: gap unchanged when chain order is randomized /
answer position counterbalanced. Measurable: re-analysis of raw first
(CPU), then small T4 arm. Decisive: order-permutation arm; if gap
tracks position, it is attention/recency, not meaning. Contribution:
separates fidelity engineering from bias science.

## H5. Skin effects transfer across languages with magnitude set by relation-phrase frequency (Daughter)
Interesting: Exp16 showed relation phrases carry +43pp. If the effect
is a semantic prior, Hebrew skins should show it scaled by phrase
naturalness; if it is English tokenization/format, it should collapse.
Known: Sclar format sensitivity; no cross-lingual isomorphic-graph
study found. Competing: translation artifacts dominate. Disprove:
Hebrew gap ≈0 with matched graphs and native-speaker-checked skins
(human QA burden must be bounded up front). Measurable: T4, fresh
graphs. Contribution: first cross-lingual boundary condition on the
phenomenon; directly relevant to Hebrew deployment.

## H6. Small-dose fine-tuning induces polarity, never truth discrimination — until a dose threshold (Weight-Space)
Interesting: Stage C v2 smoke: both arms pure polarity (D≈0). Maybe
D (truth discrimination) has a phase transition in dose/data mix, or
is unreachable by SFT on agreement-style data at any dose. Known:
sycophancy is preference-shaped (Sharma); steering moves agreement
(CAA). Competing: our recipe was simply wrong (no user-correct
contrast). Disprove: contrastive pairs (user-wrong + user-correct,
matched) at modest dose produce D≥40pp with AC≥70%. Measurable: T4
LoRA sweeps, small models, days. Decisive: dose×contrast factorial
with G1–G4-style gates frozen first. Contribution: prerequisite
science for any weight reader; a clean negative kills the trait-
induction premise honestly. Gemma held-out untouched throughout.

## H7. Weight readers detect provenance, not traits (Weight-Space)
Interesting: Paul (arXiv:2604.08844) cross-method AUC 0.00 suggests
spectral features encode recipe. Known: task arithmetic needs shared
base. Competing: trait signal exists but needs better features.
Disprove: reader trained on method A predicts behaviorally-gated trait
in method B, held-out family, AUC≥0.75. Measurable: CPU/T4 once H6
produces gated checkpoints. Decisive: cross-method matrix, artifact
baselines mandatory. Contribution: either first cross-method trait
reader or a bounded impossibility result.

## H8. Serving optimizations change behavioral constructs, not just perplexity (cross, unforced)
Interesting: prefetch-steered routing makes outputs timing-dependent;
KV quantization is "nearly lossless" by perplexity only. Known:
Daughter gives a sensitive behavioral assay (skin gap) with known
effect sizes. Competing: NF4/quantization effects are pure noise.
Disprove: skin gap and derived accuracy invariant (±2pp) across
FP16/NF4/KV-quant settings on identical items. Measurable: T4, reuse
Exp19-style items fresh-seeded. Contribution: measurement-invariance
evidence for deployed-vs-evaluated model identity. Note: this uses
Daughter's assay as an instrument; it does not merge project claims.

## H9. Scaffold = test-time compute allocation; difficulty prediction beats uniform scaffolding (Daughter/systems)
Interesting: Snell allocation-by-difficulty vs uniform scaffold.
Known: scaffold costs tokens; most items may not need it. Competing:
scaffold benefit is uniform. Disprove: difficulty-gated scaffold
(small classifier / confidence) fails to match full scaffold at ≤50%
tokens. Measurable: T4 + CPU analysis. Contribution: cost–accuracy
frontier for structured reasoning, priced in tokens.

## H10. Expert-cache admission under compute-saved beats LRU expert caching (Memory Frontier, MoE)
Interesting: MoE expert prefetch prediction is 93–98% accurate
(arXiv:2511.10676), yet expert caches still use recency. Known:
admission wins in classic caches; expert reuse value varies by layer.
Competing: prediction accuracy makes admission irrelevant. Disprove:
CPU trace simulation (public routing traces or synthetic) shows
admission ≤ LRU under compute-saved. Contribution: transfers the one
robust Memory Frontier finding to the fastest-growing serving layer.

## H11. One-hit wonders are predictable from metadata alone (Memory Frontier)
Interesting: admission usually needs content/frequency sketch;
metadata-only prediction (length, tenant, template id, time) would be
privacy-cheaper. Known: S3-FIFO filters one-hits reactively.
Competing: metadata carries no signal beyond length. Disprove: AUC
≤0.55 for one-hit prediction on held-out families. Measurable: CPU.
Contribution: admission without content inspection — deployable where
sketches are not.

## H12. Truth probes alias affirmation in sycophancy-relevant representations (Weight-Space/interpretability)
Interesting: Binkyte construct aliasing may explain why "honesty"
directions fail behaviorally. Known: geometry-of-truth linearity;
our polarity-collapse result is the behavioral twin. Competing: probe
tracks falsity robustly under polarity flip. Disprove: probe AUC
stable when affirmation mapping inverts. Measurable: T4 activations,
small model. Contribution: measurement-validity result linking probe
literature to induction failures.

## Explicitly rejected
- Another adaptive eviction controller for the abstract simulator:
  three mechanistic failures (oracle, free-switching, context gating)
  say the abstraction/ceiling is the problem, not controller choice.
- Quantization-from-weights as flagship: answered in literature
  (KIVI/KVQuant/BitNet); our frozen pilot is a closure task, not
  discovery.
- Multi-agent routing revival: NO-GO already earned; no new mechanism
  proposed.
- Consciousness/brain-equivalence weight claims: no operationalization,
  excluded by project rules.
- CXL hardware build: no hardware access; simulation would not be
  evidence.
- Scaling Daughter to a frontier API model as "generalization": cost,
  no raw access, and Stage 2 Mistral already tests family transfer
  cleanly.
- Bigger sycophancy benchmark: construct proliferation is the disease
  (Sharma/ELEPHANT/SYCON incomparable), not the cure.
