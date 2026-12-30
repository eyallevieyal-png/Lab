# THESIS_ASSESSMENT.md — Adaptive AI Infrastructure (2026-12-30)

Thesis: AI infrastructure can dynamically and predictively orchestrate
compute, memory capacity, memory hierarchy, and data movement — originating
in CXL memory pooling / cost reduction, generalized to predictive
orchestration of compute, memory, and data movement in low-bit LLM inference.

## Is it valid, achievable, differentiated?
- Scientifically valid as a direction: placement and movement decisions in
  LLM inference are genuinely predictive problems (prefix reuse, expert
  routing, KV lifetime), and memory bandwidth/capacity bind real systems.
- Practically achievable in pieces: each sub-mechanism already exists
  somewhere. Predictive KV prefetching (PEEK, Mooncake-style disaggregation),
  speculative decoding (predictive compute), hierarchical KV storage
  (GPU/host/CXL tiers), workload-aware scheduling and admission (production
  serving stacks) all implement parts of the thesis today.
- Differentiated as stated: **no.** "Predictive orchestration" alone is not
  novel; it is the industry's current direction. Our own results reinforce
  this: adaptive layers above static admission failed repeatedly, and
  production-trace literature shows simple policies are hard to beat.

## The possible missing mechanism
What existing work largely lacks is a *joint, cost-denominated* decision
layer: one controller that prices a memory action in units of compute saved
and bytes moved — across admission, prefetch, tier placement, and precision —
with calibrated confidence and an explicit do-nothing option, evaluated on
compute-saved rather than hit rate. Components exist; the unified,
confidence-gated, cost-priced arbitration across mechanisms, with honest
negative-result discipline, is the only candidate gap we can currently name.
It is a hypothesis, not an established opening: E1/E3 in NEXT_EXPERIMENTS.md
are designed to test its cheapest falsifiable slices.

## Long-term destination vs next experiment
Destination: a small open-source orchestration component for an existing
serving stack (vLLM-class), not a new serving system. Next experiment must
stay CPU/free-T4: E1 tests whether depth-weighted compute-saved admission
beats static admission — if the metric change alone reveals no headroom, the
joint-controller thesis loses its cheapest support and should be narrowed.

## The five questions
1. **Smallest meaningful breakthrough:** a preregistered, replicated result
   that a confidence-gated, cost-priced admission/prefetch decision beats the
   strongest static baseline on compute-saved (not hit rate) on realistic
   prefix-tree traces, with the failure regime mapped. One mechanism, one
   metric that matters, honestly bounded.
2. **To a working component:** implement as a policy plugin in an open
   serving stack, measure end-to-end TTFT/TPOT and bytes moved under load,
   show no regression on adversarial/no-reuse workloads, ship with the
   negative regimes documented.
3. **Hardware validation eventually required:** real GPU serving runs
   (beyond T4) with production-like traces; host-memory tier measurements;
   CXL pooled-memory latency/bandwidth data before any CXL claim. None of
   this is assumed available now.
4. **Genuinely novel vs literature:** currently nothing proven. Candidate
   novelty is only the joint cost-priced, confidence-gated arbitration with
   compute-saved evaluation — unproven until E1/E3-class results exist.
5. **Realistic path:** independent research → public repo with frozen
   protocols and negative results (already the practice) → small open-source
   plugin if E1-class results replicate → workshop/short paper on the
   mechanism and its failure map → commercial technology only if a serving
   team adopts the component; no credible shortcut from simulation PASSes.
