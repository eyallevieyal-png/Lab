# Research Director Assessment (2026-12-30)

Where the lab stands: a disciplined negative-results program with one
robust positive structural finding and no verified breakthrough.

Learned, with evidence:
- Admission/bypass dominates: +6.5pp over LRU; static admission is the
  bar every adaptive idea must clear, and none has.
- Adaptivity failures are mechanistic, not tuning misses: oracle timing
  fails (Admission-First), free switching fails the gate (Regime-Aware),
  key-property gating fails on context (iter14/15). That is real knowledge.
- Metric choice can flip conclusions (cost vs hit rate). The program has
  been optimizing a proxy the production literature distrusts.

Not learned:
- Anything about real LLM serving: no prefix-tree traces, no depth-weighted
  recompute, no scheduling/contention, no H100/CXL/MoE measurement.
- Whether any adaptive mechanism beats static admission under realistic
  cost — the current FAILs are synthetic-regime results.
- Quantization residual question: pilot frozen, never run.

Challenge to the program: the abstraction layer may be wrong. Abstract
equal-size cache simulation has produced clean FAILs whose external
validity is unknown, while the literature's production traces suggest
recency + one-hit demotion + compute-aware value is the real structure.
Continuing to invent controllers for the simulator risks optimizing the
simulator. The next phenomenon, if any, is most likely at the
metric/value layer (E1) or the state-context layer (E2), not in another
eviction variant.

Breakthrough probability is maximized by: one depth-weighted,
compute-saved experiment with Belady bound and strong static baselines;
matched-control gate tests with endpoint metrics; and closing lines
cleanly when gates fail. Repeated FAILs with diagnosis is progress;
repeated FAILs in the same abstraction is not.
