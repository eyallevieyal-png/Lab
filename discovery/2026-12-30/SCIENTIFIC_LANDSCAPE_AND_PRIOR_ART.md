# Scientific Landscape and Prior Art (2026-12-30)

Scope note: references below were verified by web search on 2026-12-30.
Preprints are labeled as such. No citation was invented; where author
lists varied between versions, that is noted rather than guessed.
The three internal projects (Memory Frontier Labs, Daughter,
Weight-Space Intelligence) are independent; prior art is mapped per
project, not merged.

## 1. Cache admission, prefix reuse, predictive orchestration

Classics. ARC (Megiddo & Modha, FAST'03) balances recency/frequency
adaptively with ghost lists. TinyLFU (Einziger et al., arXiv:1512.00727;
ACM TOS 2017, DOI 10.1145/3149371) made admission — deciding whether a
candidate deserves to displace the victim — the central mechanism.
LeCaR (Vietri et al., HotStorage'18) claimed up to 18x over ARC at very
small caches via regret-weighted LRU/LFU; CACHEUS (Rodriguez et al.,
FAST'21) then documented LeCaR lagging ARC/LIRS/DLIRS on many production
workloads and showed expert ensembles best-or-tied in 87% of 17,766
simulations over 329 workloads. S3-FIFO (Yang et al., SOSP'23, DOI
10.1145/3600006.3613147) showed a small probationary queue filtering
one-hit wonders beats state-of-the-art miss ratio on 6,594 traces.

LLM serving. PagedAttention/vLLM (Kwon et al., SOSP'23,
arXiv:2309.06180) made block sharing practical. SGLang/RadixAttention
(Zheng et al., NeurIPS 2024, arXiv:2312.07104) keeps finished requests'
KV in a radix tree with LRU eviction and cache-aware scheduling.
Mooncake (Qin et al., arXiv:2407.00079) is the strongest production
evidence (Kimi): KVCache-centric disaggregated scheduling. CacheBlend
(Yao et al., EuroSys'25, arXiv:2405.16444) breaks exact-prefix reuse:
non-prefix chunk KV fusion with selective recompute. LMCache
(arXiv:2510.09665, 2025 preprint; author order varies by version) adds
an external KV layer for vLLM/SGLang. Within-sequence eviction is a
different problem: StreamingLLM attention sinks (Xiao et al., ICLR
2024, arXiv:2309.17453), H2O heavy hitters (Zhang et al., NeurIPS 2023,
arXiv:2306.14048), SnapKV (Li et al., NeurIPS 2024, arXiv:2404.14469).

Prediction. SpeCache (Jie et al., arXiv:2503.16163) speculatively
prefetches KV pairs. WG-KV (Huang et al., arXiv:2512.17452) learns
write-gating admission inside long-context sequences — admission, but
not cross-request prefix admission. Continuum (Li et al.,
arXiv:2511.02230) pins agent KV with cost-derived TTL. PEEK (Xie et
al., arXiv:2607.02525, preprint under review) uses the waiting queue's
radix tree for admission/eviction protection, reporting large gains
where prefix structure exists and parity where it does not.

Gaps that matter for us:
- No canonical compute-saved metric. Papers report hit rate, TTFT, or
  throughput separately, unnormalized by prefix length, recompute cost,
  transfer bytes, or partial-recompute quality. Cross-paper comparison
  is therefore weak. This is exactly the E1 opening.
- Admission is nearly absent in production prefix caches (SGLang/vLLM/
  Mooncake insert then LRU-evict), while TinyLFU/S3-FIFO/WG-KV say
  entry filtering is the strong mechanism. The transfer to
  cross-request prefix blocks under a compute-saved metric is unproven.
- "LRU is hard to beat" vs one-hit-wonder results is unresolved for
  prefix-block traces specifically; no open benchmark settles it.
- Exact vs approximate reuse (RadixAttention vs CacheBlend) has no
  shared quality-vs-compute accounting.

## 2. Model behavior: sycophancy, CoT, framing

Sycophancy. Sharma et al. (ICLR 2024, arXiv:2310.13548): preference
data itself rewards sycophantic answers. ELEPHANT (Cheng et al.,
arXiv:2505.13995): social sycophancy as face preservation, +45pp vs
humans. SYCON Bench (Hong et al., Findings EMNLP 2025,
arXiv:2505.23840): multi-turn flip under pressure. Three different
constructs; rankings are not comparable across them. Our Weight-Space
operationalization (agreeing with a wrong user-proposed answer, with
user-correct controls) is narrower and cleaner than all three — and
its Stage C v2 smoke showed both arms collapsing to pure polarity
shift (D≈0), i.e. the induction produced agreement/disagreement
reflexes, not truth discrimination.

CoT faithfulness. Turpin et al. (NeurIPS 2023, arXiv:2305.04388):
biasing features change answers without CoT mention. Lanham et al.
(arXiv:2307.13702): reliance on CoT varies by task; filler does not
reproduce the gain; larger models less faithful. Chen et al.
(arXiv:2505.05410): reasoning models disclose hint use <20% of the
time. Wang (arXiv:2606.30128, preprint): content, not length, matters;
length-matched filler does not reproduce verbose-CoT gains.
Sclar et al. (ICLR 2024, arXiv:2310.11324): meaning-preserving format
changes swing accuracy up to 76 points. Consequence: any scaffold
claim without a format/length-matched sham is uninterpretable.
Daughter Exp19 v2 is, to our knowledge from this search, unusually
clean here: sham enumeration preserved a +64.81pp skin gap while the
connected scaffold reduced the residual to +3.70pp (negligible). The
open confound is internal: connectivity vs verdict-forcing are bundled.

Representations. RepE (Zou et al., arXiv:2310.01405), CAA steering
(Panickssery et al., arXiv:2312.06681), Geometry of Truth (Marks &
Tegmark, arXiv:2310.06824), single refusal direction (Arditi et al.,
NeurIPS 2024, arXiv:2406.11717) support linear-direction causality in
places. Binkyte et al. (arXiv:2612.09097, preprint) show truth probes
can track affirmation instead of falsity (construct aliasing, r≤−0.93
reversals). Linear readability is not construct validity.

## 3. Weight-space

Task arithmetic (Ilharco et al., ICLR 2023, arXiv:2212.04089),
TIES-Merging (Yadav et al., NeurIPS 2023, arXiv:2306.01708), and DARE
(Yu et al., arXiv:2311.03099) all require a shared base/initialization;
interference and sign conflict are the core phenomena. Diff
Interpretation Tuning (Goel et al., arXiv:2510.05092) describes weight
diffs after dedicated training on synthetic diffs, limited
generalization. Spectral LoRA geometry (Paul, arXiv:2604.08844,
preprint, pre-registered): perfect within-regime objective
classification, total cross-method collapse (AUC 0.00). The unproven
claim in this literature is precisely ours: behavior prediction that
survives held-out family AND held-out training method, gated by an
independent behavioral threshold. Nobody in this search has shown it;
the nearest results suggest provenance detection is easy and trait
detection is the hard, possibly ill-posed, part.

## 4. Cross-domain: measurement, quantization, speculation

Measurement validity is the recurring failure: SAEBench (arXiv:
2503.09532, ICML 2025) proxy metrics do not predict practical utility;
auto-interpretability metrics do not distinguish trained from random
transformers (arXiv:2501.17727); contamination detection is unreliable
and inflation estimates span ~6–40% (GEM 2026 review; Deng et al.,
NAACL 2024, arXiv:2311.09783); LLM measurement "phantoms" (arXiv:
2507.04491). Quantization: KIVI (ICML 2024, arXiv:2402.02750) and
KVQuant (arXiv:2401.18079) make 2–3 bit KV nearly lossless by
perplexity; BitNet b1.58 (arXiv:2402.17764) trains ternary weights
natively. CXL/PNM systems (CENT, ASPLOS 2025, arXiv:2502.07578, DOI
10.1145/3676641.3716267; arXiv:2511.00321) report large gains under
non-uniform baselines. Speculation crosses from lossless (EAGLE-3,
NeurIPS 2025, arXiv:2503.01840) to lossy (speculating experts,
arXiv:2603.19289; pre-attention expert prediction 93–98%,
arXiv:2511.10676). Prefetch-steered routing (arXiv:2610.34721) shows
cache-aware routing can make outputs timing-dependent — the served
model silently differs from the evaluated model. Test-time compute
(Snell et al., arXiv:2408.03314; s1, arXiv:2501.19393) allocates by
difficulty; mutual-information context compression (arXiv:2512.21720)
prices context in bits/token. No shared rate–distortion accounting
connects reasoning tokens, KV precision, CXL transfer, expert choice,
and model size under one budget.

## 5. What is genuinely open (our reading)

1. A compute-saved metric with oracle/regret bounds for prefix
   admission — definitional work nobody has standardized.
2. Connectivity vs verdict-forcing as separable causal factors in
   scaffold effects, with sham controls — Daughter is positioned.
3. Whether truth discrimination (not polarity) is inducible at all by
   small-dose fine-tuning, and its dose–response shape — prerequisite
   for any weight-reader claim.
4. Behavioral invariance of serving optimizations: do KV quantization
   / cache-aware routing change measured behavior constructs, not just
   perplexity?
5. Cross-method, cross-family weight-space trait prediction — likely
   negative, and a clean negative would itself be a contribution
   against provenance-detection hype.
