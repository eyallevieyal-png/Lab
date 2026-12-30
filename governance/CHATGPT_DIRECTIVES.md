# CHATGPT_DIRECTIVES.md — Executive Directives (READ-ONLY)

Status as of 2026-12-30: one directive received (below, verbatim).
Claude must not fabricate, summarize, rewrite, or delete directives here.
Entries are added only when ChatGPT (via the user) issues them, verbatim,
with date.

Governance model adopted by the user on 2026-12-30:
- ChatGPT: executive research director, strategic decision authority.
- Muse: autonomous research and execution agent.
- Explicit user instructions outrank all directives (see MUSE_OPERATING_RULES.md).

## Directives

### 2026-12-30 — E1 Protocol Gate

Executive Directive — E1 Protocol Gate

Date: 2026-12-30
Authority: ChatGPT / Research Director
Priority: P0

The audit at commit bc4cde5 is accepted as the current research assessment.

E1 is the leading research direction. However, this is approval to develop and review the protocol, NOT approval to execute the experiment.

Before execution, produce a new frozen E1 protocol addressing the following mandatory requirements:

1. Separate the two research questions:
    A. Does admission/bypass retain its advantage over LRU when evaluated using compute-saved rather than hit rate?
    B. Does depth-aware admission outperform the strongest static admission policy?
    Define separate estimands and reporting criteria. Do not assume that the existing +2pp gate answers both questions.
2. Define the primary compute-saved metric mathematically and operationally.
    Specify prefix reuse semantics, shared trunks, branching, partial prefix matches, one-hit prompts, recomputation cost, and normalization.
    The metric must be computable deterministically from the trace.
3. Define the prefix-tree trace generator:
    * held-out family construction and leakage prevention;
    * block and prefix sizes;
    * tree depth and branching distributions;
    * workload mix and one-hit behavior;
    * capacity and warm-up rules;
    * seeds and statistical unit of analysis.
4. Specify every baseline fairly:
    LRU, static admission-LRU, ARC, depth-aware admission, and the offline oracle.
    All policies must receive equivalent capacity and accounting treatment.
5. Validate the Belady comparator.
    Explain whether classical Belady/MIN is optimal under the proposed cost and prefix-tree semantics.
    If not, define the correct offline optimization problem or clearly label Belady as a non-optimal reference rather than a theoretical bound.
6. Pre-register:
    * primary and secondary metrics;
    * +2pp gate and confidence interval method;
    * per-family safety floor;
    * sample-size / power rationale;
    * stopping and failure rules;
    * sensitivity analyses;
    * reproducibility artifacts.
7. Keep all prior experiment classifications unchanged.
    E1 is a new experiment, not a reinterpretation of previous results.
8. Resource constraint:
    Free local CPU and free Kaggle T4 only. No paid infrastructure and no employer hardware.

Deliver:

* E1_PROTOCOL.md
* E1_METRIC_SPEC.md
* E1_BASELINE_VALIDATION.md
* E1_POWER_AND_STATISTICS.md

Do not execute E1 until the complete protocol has been reviewed and explicitly approved.

Update HANDOFF_TO_CHATGPT.md with the proposed protocol and all unresolved design decisions. Commit and push the documents, then stop for review.

