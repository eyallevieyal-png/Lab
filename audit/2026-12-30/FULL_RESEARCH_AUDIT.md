# Memory Frontier Labs — Full Research Audit (2026-12-30)

Independent personal research. Authoritative source: GitHub `eyallevieyal-png/Lab`
incl. `updates/2026-12-30/`, cross-checked against local originals. Numeric
copies match; conflicts are listed in §7, not silently resolved.

## Verdict table

| Track | Verdict | Binding number |
|---|---|---|
| Aged LFU | FAIL | +1.67pp vs +3pp gate |
| Regime-Aware | FAIL | +1.47pp vs +2pp gate; ML +0.54pp |
| Admission-First A2 | FAIL, conclusive | min_p −0.168pp vs +1.0pp; upper bound <+1.0 for 6/8 claim members |
| Exploratory iter14/15 | FAIL | cyclic-mix guards −8.62/−3.54pp vs −1.00pp |
| Quantization-from-weights | EXPLORATORY, pilot NOT TESTED | prior art answered (NSDS/KurtBoost/AlphaQ); frozen Q1–Q3 pilot unrun |
| Prefetch gating sim 2026-12-30 | PASS, in-simulation only | p=0.7 −43.12% cost (gate −15%); p=0.3 +24.39% |
| GPU measurement | INCONCLUSIVE / preliminary | free T4 only; H-LINK/H-HIT untested as preregistered |

## A. Memory orchestration

Admission/bypass is the dominant term in every independent test:
~+6.5pp over LRU (Admission-First: 63.72 vs 57.22), Admission-LRU 65.4%
dominant baseline in Regime-Aware. Every adaptive layer on top of static
admission failed its preregistered gate for documented mechanistic reasons,
not threshold proximity:

- **Aged LFU**: advantage only slow-overlap (+4.57pp) and returning
  (+2.55pp); fast drift −15.93pp. Always-insert aging is fundamentally
  wrong under fast drift.
- **Regime-Aware**: even free oracle switching +1.76pp < 2pp gate. Once
  admission is in the expert set, regime selection adds ~1.5pp. ML detector
  no benefit. Weaknesses: 5x shadow metadata, unfaithful W-TinyLFU-like
  baseline, synthetic equal-size blocks, no prefix contiguity.
- **Admission-First**: oracle-timed relaxation subgroup min_p −0.260pp —
  even perfect timing of this action fails. Static margin within 0.134pp.
  Safety floors breached in 4/8 families; CPU ratio 1.82x vs 1.2x gate.
  Fundamental for this relaxation action; not a falsification of all
  adaptivity (sketch-aging diagnostic +0.291pp, exploratory, <<1pp).
- **ARC/alternatives**: drift9 near-parity −0.105pp vs ARC (iter12,
  exploratory). No policy tested beats ARC + admission jointly.

## B. Exploratory iterations

iter2 PASS (+3.25pp) did not survive iter3 generalization vs ARC — do not
cite as established. iter14 regularity gate fixed pure cyclic (0→45.43%)
but not cyclic-mix context; iter15 age branch traded regimes and worsened
excl-mix by 0.69pp. Lesson, stated in reports: missing discriminator is a
*state* property (false-trigger vs genuine recovery), not another key
property. Tuning this line stopped correctly.

## C. Quantization

Sensitivity-from-weights is answered: NSDS (EMNLP 2026), KurtBoost,
AlphaQ; HQQ data-free; HAWQ/SpQR sensitivity allocation. Identifiability
bound is fundamental: sensitivity = f(weights, activations, downstream
gain); latter two invisible from weights (analytic counterexample 2.19x).
Residual narrow question: small models (<7B), Spearman vs per-layer ground
truth, GGUF position+role baseline at equal real bits, cross-family
transfer. Frozen pilot Q1 Spearman ≥0.70 held-out and ≥0.10 over position;
Q2 ≥10% ΔPPL at 3.0 and 4.0 bpw; both must pass. NOT TESTED on real models.

## D/E. Weight-Space and Daughter

Independent projects; no claims merged. Relationship is methodological
only: preregistration, frozen gates, raw audit, FAIL discipline. Their
results neither support nor weaken memory-orchestration claims.

## Literature position (novelty check)

No mechanism here is novel generically: ARC (2003), TinyLFU/W-TinyLFU,
LeCaR/CACHEUS, WG-KV learned KV admission (2025), PEEK queue-aware prefix
admission, Mooncake/HiCache tiered prefix pools, CacheBlend, Beluga CXL
KV pool, classical confidence-gated prefetching, MoE expert prefetch
(ProMoE etc.). Most damaging external evidence: production-trace study
(>20B tokens) finding plain LRU robust for prefix reuse, frequency often
harmful, hit rate a poor proxy for compute saved. Defensible contribution
is boundary science: exactly when adaptivity beats strong static
admission-LRU, at what metadata/switching cost, on realistic traces, with
endpoint metrics (TTFT/TPOT/goodput/compute-saved), not hit rate alone.

## Measurement weaknesses (program-level)

1. Synthetic equal-size blocks; no prefix-tree contiguity, depth-dependent
   recompute cost, scheduling, batching, or transfer contention in the
   confirmatory simulations. Abstract-cache results do not establish
   LLM-serving claims.
2. Hit rate as primary metric — literature warns it does not predict
   compute saved. Cost-per-byte daily sim showed +3.37pp cost with
   −33.33pp hit rate: metric choice flips conclusions.
3. No real trace, no H100/CXL/MoE measurement; T4 preliminary only.
4. Baselines occasionally unfaithful (W-TinyLFU-like) or asymmetric
   (A0 unbounded metadata in claim set, acknowledged).

## Conflicts (explicit)

1. Admission-First PROTOCOL.md retains pre-run "design only / NOT READY"
   framing next to executed FAIL report; supersession not reconciled in
   protocol itself. Report + freeze decisions are authoritative for outcome.
2. STATUS "oracle-timed also negative" is true only for subgroup min_p;
   A5 overall 63.94% > A0 63.89%.
3. STATUS quantization line omits frozen unrun pilot: open-deprioritized,
   not closed.
4. Iter14 criterion A passed (+1.583pp); FAIL rests on B/C guards.
5. Hardware descriptions conflict in imported context; no work machine
   assumed anywhere in this audit.
