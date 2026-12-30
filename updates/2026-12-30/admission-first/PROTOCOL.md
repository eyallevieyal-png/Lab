# Admission-First Memory Management — Revised Protocol

Status: **design only; NOT approved for execution.** No experiment has been
implemented or run under this protocol. Previous experiments and artifacts are
unchanged: Aged LFU remains FAIL against its preregistered +3pp threshold;
Regime-Aware Memory Orchestration remains FAIL (statistical controller
+1.47pp over Admission-LRU vs a 2pp gate). This protocol does not retune that
controller, reinterpret those results, or claim applicability to LLM serving.
LLM-serving applicability would require a separate evaluation with real
traces, prefix contiguity, transfer costs, and concurrency.

**Red-team correction (2026-12-28).** An independent red-team review returned
**NOT READY** for the previous revision on two blockers: (1) PASS was possible
without beating the strongest fixed policy, because the gated comparator was
a single policy selected on validation (plus a separate A1 gate), so another
fixed policy could beat the candidate on held-out traces while every gate
passed; (2) inference was inconsistent with the F1–F8 strata, because the
estimand was an unweighted trace mean and the cluster bootstrap resampled
configs unstratified, so resamples could change the family mix that the
design fixes. This revision corrects both, throughout: the claim is now
superiority over **every** policy in a frozen claim set `S_claim`
(Section 3.1), evaluated by `min_p` over that set; the estimand is the
family-balanced mean with weights `w_f = 1/8` (Section 6); inference is a
stratified cluster bootstrap within families with simultaneous max-t bounds
over all claim-set contrasts (Section 8.2); the performance gate is the
three-state rule of Section 11. No threshold was lowered to achieve this;
the corrected performance gate is strictly harder to pass than the previous
G1+G2+G7 combination. Change log: Appendix D. Appendices B and C are
historical and are superseded wherever they conflict with this correction.

Recommendation at the end of this document: **READY FOR APPROVAL** of the
corrected design (Appendix D), subject to the explicit decisions listed in
Section 14 — in particular A0 inclusion, W-TinyLFU-AW scope, superiority
(+1.0pp over every claim-set policy) vs a non-inferiority claim, and the
config budget. That is not approval to run; implementation and execution
wait for explicit approval of this protocol including those decisions.
**Design only** until then; no GPU is required or claimed — when approved,
this is a local CPU simulation.

---

## 1. Question and hypotheses

Held-out results from the orchestration lab (cap=128, N=30,000, 96 paired
traces): LRU 57.0%, LFU 54.5%, Aged LFU 56.8%, simplified W-TinyLFU-like
58.4%, Admission-LRU 65.4%, statistical shadow controller 66.9% (+1.47pp over
Admission), ML shadow controller 65.9%. Admission was worth +8.4pp over LRU;
policy selection among five shadow policies added only +1.47pp, concentrated
in fast drift (+6.95pp) and mixed regimes (+3.43pp). Note what this does
**not** show: +1.47pp was measured against Admission-LRU only. It is not
evidence of any particular margin over TinyLFU-LRU, W-TinyLFU-FW, or the
static-margin policies in `S_claim` (Section 3.1), which may be stronger;
the minimum margin over `S_claim` is exactly what this protocol tests.

**Central hypothesis (H):** adaptive admission strictness — relaxing bypass
when the workload drifts, tightening it when stable or scan-like — inside a
single cache, without shadow experts, beats **every** fixed policy in the
frozen claim set `S_claim` (Section 3.1) by at least +1.0pp in point
estimate on the family-balanced estimand (Section 6), with simultaneous
evidence that each margin is positive (Section 11, gate GP), at a small
fraction of the shadow controller's overhead, without material loss in any
family relative to any claim-set policy (gate G4). "Every policy in
`S_claim`" is the claim; "every conceivable fixed policy" and "the strongest
possible fixed policy" are not claimed, because `S_claim` is a finite,
named set.

Sub-hypotheses, each separately falsifiable:

- **H1 (mechanism):** temporary admission relaxation after a genuine phase
  change reduces transition penalty vs static admission.
- **H2 (detection):** a past-only online signal triggers relaxation early
  enough, and rarely enough in stable regimes, to keep most of the
  oracle-timed reference benefit (Section 4).
- **H3 (safety):** relaxation does not materially hurt stationary, scan, or
  cyclic workloads, measured against every claim-set policy in those
  families (gate G4 is a `min_p` rule, Section 11).
- **H4 (parsimony):** adaptive admission beats **each** of the five static
  margins A1(-2), A1(-1), A1(0), A1(+1), A1(+2) individually; if any fixed
  margin is within +1.0pp of it, adaptivity over static admission is not
  established, regardless of margins over other policies.
- **H5 (baseline honesty):** the gain survives each faithful baseline in
  `S_claim` individually — A0, TinyLFU-LRU, W-TinyLFU-FW (and W-TinyLFU-AW
  if it is in `S_claim`) — not only the previous lab's admission baseline.

H4 and H5 are not separate gates any more: they are components of the single
`min_p` performance gate GP, because every A1 margin and every baseline is
an element of `S_claim`. There is no outcome in which GP passes while H4 or
H5 fails on held-out traces.

## 2. Mechanism and variants

Single cache, LRU eviction by default (eviction varied only in ablations).
On a miss with a full cache, candidate `x`, LRU victim `v`:

```
admit iff sketch(x) > sketch(v) + margin(t)
```

`margin(t)` is the single control knob. All non-oracle variants are online,
past-only, deterministic given the recorded seed, one cache and one sketch,
no shadow experts, no future information.

- **A0 — Admission-LRU replica.** Margin 0, exact ghost counts capped at 15,
  halved every `10*cap` accesses; exact replica of the previous lab, verified
  bit-for-bit on previous traces as an implementation check, not a result.
  Its exact-count metadata is unbounded in distinct keys (Section 7); it is a
  claim-set member (Section 3.1), not a deployable candidate. Whether A0
  stays in `S_claim` despite its unbounded metadata is an explicit approval
  decision (Section 14, D1); the default in this protocol is that it stays,
  and removing it narrows the claim as specified there.
- **A1(m) — Static margins (CMS), five separate policies.** Margin
  `m in {-2,-1,0,+1,+2}` sketch-count units on the same Count-Min Sketch
  (CMS) as the candidate. **All five** are elements of `S_claim`
  (Section 3.1); no margin is selected on validation for the claim, and no
  margin may be dropped because it performs well. Tests H4 under identical
  metadata. (Validation may still choose the candidate's own base/relaxed
  margins from this grid; that does not remove any static margin from
  `S_claim`.)
- **A2 — Drift-triggered relaxation (primary candidate unless validation
  selection rule picks A3).** Detector of Section 5; on trigger, margin drops
  to a validation-chosen relaxed value for a validation-chosen bounded window,
  then returns to the validation-chosen base margin, with cooldown and
  hysteresis. All values frozen before held-out generation.
- **A3 — AIMD margin controller.** Additive decrease on bypass-regret signal,
  multiplicative increase on admission-waste signal; gains validation-chosen.
- **A4 — Adaptive sketch aging.** Margin fixed at the validation-chosen
  static value (the same value as the candidate's base margin);
  sketch halving interval shortens under detected drift. Separates "forget
  faster" from "admit easier."
- **A5 — Oracle-Timed Diagnostic Reference (diagnostic only; Section 4).**

Primary-candidate selection rule, preregistered: A2 vs A3 by higher
validation family-balanced cost-adjusted hit rate (Sections 6 and 8:
weights `w_f = 1/8`, config means within families; primary trigger cost);
tie goes to A2. The selected candidate is frozen before held-out generation.
The non-selected candidate is reported descriptively as secondary (its
`min_p` margins over `S_claim` shown for context, without a verdict) and
cannot rescue a primary FAIL or INCONCLUSIVE; any inferential claim about
the secondary candidate would require a new preregistered protocol, not a
post-hoc correction applied to this one.

## 3. Baselines and the claim set `S_claim`

### 3.1 Claim set `S_claim`: superiority over every member (red-team correction)

The previous revision gated on a single "best-fixed comparator" selected on
validation, plus a separate gate against the validation-selected A1 margin.
That design allowed PASS while an unselected fixed policy — another A1
margin, TinyLFU-LRU, or W-TinyLFU-FW — beat the candidate on held-out
traces. The red team correctly called this a blocker: the claim implied
"beats the strongest fixed policy" but the gates did not test it.

**Corrected definition.** The claim set is frozen before held-out generation
and contains every fixed policy the claim is made against:

```
S_claim = { A0 Admission-LRU replica,
            A1(-2), A1(-1), A1(0), A1(+1), A1(+2)   (all five static margins),
            TinyLFU-LRU (faithful paper design, Section 3.2),
            W-TinyLFU-FW (fixed-window, Section 3.3) }
          plus W-TinyLFU-AW if and only if it is implemented and passes the
          Section 3.3 unit tests before the freeze hash is taken.
```

So `|S_claim|` is 8, or 9 with AW. Membership rules:

- **No validation selection.** Validation performance never adds, removes, or
  ranks members for gating. A validation ranking may be reported
  descriptively; it has no inferential role. In particular the strongest
  member on validation and the strongest member on held-out traces may
  differ, and the gates do not care: they test all members.
- **AW membership is decided by implementation readiness only**, before
  freeze, never by AW's validation performance. If AW is absent, the claim
  explicitly excludes full W-TinyLFU (Sections 13–14, D2). If AW is present,
  it must be beaten like every other member.
- **A0 membership** is the default above; excluding A0 is possible only as
  an explicit pre-freeze approval decision that renames and narrows the
  claim (Section 14, D1). A0 may not be dropped after seeing results, and
  its unbounded metadata may not be used post hoc to dismiss a failure
  against it while it is in `S_claim`.
- **No post-freeze membership change.** If a member is found invalid after
  freeze (e.g. a fidelity bug), the performance verdict is INCONCLUSIVE
  (Section 11); the member is not silently removed to rescue PASS. A
  confirmatory rerun needs a new freeze and fresh held-out configs/seeds
  (Section 10).
- Random admission and oracle admission are controls/diagnostics, never in
  `S_claim`. LRU/LFU/Aged LFU are continuity references, not in `S_claim`
  (they are dominated by admission policies in the prior lab; including them
  could only weaken the claim set, and the claim is stated as superiority
  over `S_claim`, not over every policy ever proposed).

**What `min_p` means.** For each `p in S_claim`, let `theta_p` be the
family-balanced margin of the candidate over `p` (estimand, Section 6), and
`theta_hat_p` its estimate. Because the candidate term is common,
`min_p theta_hat_p >= +1.0pp` holds if and only if the candidate's balanced
adjusted hit rate is at least +1.0pp above the **maximum** balanced adjusted
hit rate over `S_claim` on held-out traces — i.e. above the strongest
claim-set member as measured on the held-out set, whoever it is. Inference,
however, is **not** a naive interval against that post-hoc maximum (which
would ignore selection): it is simultaneous over all `p in S_claim`
(Section 8.2), so the identity of the strongest member cannot be exploited.
Per family, the strongest member may differ again; safety gate G4 therefore
also uses `min_p` within each family (Section 11).

**Claim scope, stated exactly.** A PASS licenses only: "on the
family-balanced held-out estimand, the candidate's point-estimate margin was
at least +1.0pp over every policy in `S_claim` [list them], with simultaneous
95% lower bounds above 0 for every margin." It does not license "proven
margin at least +1.0pp" (the lower bounds are against 0, not against
+1.0pp; see Section 11), "beats full W-TinyLFU" (unless AW is in `S_claim`
and beaten), "beats the strongest possible fixed policy," or any
LLM-serving claim.

### 3.2 TinyLFU-LRU: paper design vs Caffeine sketch (corrected in final review)

Two different reference designs exist and must not be conflated (verified
against the TinyLFU paper description and Caffeine's `FrequencySketch` /
`BoundedLocalCache` behavior):

- **Paper TinyLFU** (Einziger, Friedman, Manes): a doorkeeper Bloom filter in
  front of a count-min sketch; first sighting in a sample sets only the
  doorkeeper; later sightings use conservative (minimal) increment — only
  counters equal to the current minimum are raised; estimate =
  `min counter + (1 if in doorkeeper)`; counters need not exceed `W/cap`;
  after `W` additions all counters are halved (floor) and the doorkeeper is
  cleared.
- **Caffeine's sketch** (used inside W-TinyLFU, Section 3.3): no doorkeeper;
  depth 4, 4-bit counters saturating at 15, sixteen counters packed per
  64-bit word, table sized at roughly one word per cache entry (at cap=128:
  128 words = 2,048 counters, i.e. width 512 per row — matching Section 7);
  every access increments the addressed counters; a sample counter advances
  only when at least one counter actually increased, and at sample size
  `10*cap` all counters are halved.

The claim-set baseline named **TinyLFU-LRU** in this protocol is the
**paper design**: doorkeeper + conservative update + estimate as above,
`W = 10*cap`, counter cap `W/cap = 10`, admission iff
`estimate(candidate) > estimate(victim)`, ties reject, no randomized
admission. Where the paper is silent, parameters are implementation choices,
recorded in the registry and labelled as such, not claimed as paper values:
doorkeeper Bloom filter 1,024 bits at cap=128 (8 bits/entry, scaling
`8*cap` bits), 3 seeded hash functions; sketch depth 4, width smallest power
of two `>= 4*cap`. Its metadata (sketch + doorkeeper + sample counter) is
accounted in Section 7's model and reported; it is a claim-set member, not bound
by the candidate budget.

The candidate/A1 sketch (Sections 2, 7) is the **Caffeine-style sketch**
(no doorkeeper, cap 15, increment-all-addressed, sample counter advancing
only on an actual increase, halving at `10*cap`). It must be named that way
in reporting; calling it "faithful TinyLFU" would be false. A1 and the
candidate share this sketch exactly, so their comparison is unaffected.

Update order, identical for every sketch policy and unit-tested: on each
access, (1) capture pre-increment estimate (detector new-key signal only),
(2) record the access in the sketch/doorkeeper, (3) serve hit or run the
admission decision with post-record estimates. One labelled deviation from
Caffeine: the simulator records every access, whereas Caffeine's read buffer
can drop read events under contention; this is a simulator simplification,
not Caffeine fidelity.

### 3.3 W-TinyLFU: fixed-window vs full adaptive-window (corrected naming)

Two distinct policies, never conflated:

- **W-TinyLFU-FW (fixed window):** the required baseline, specified below.
- **W-TinyLFU-AW (full adaptive window):** FW plus Caffeine's adaptive
  window-size hill-climbing controller (window fraction adjusted by sampled
  hit-rate feedback). AW enters `S_claim` **only if** implemented and
  passing the same unit tests before the freeze hash is taken. If AW is
  omitted, no claim of "full W-TinyLFU fidelity" or "Caffeine fidelity" is
  made anywhere; the baseline is named W-TinyLFU-FW throughout and the
  omission is a stated limitation (Section 13).

**W-TinyLFU-FW specification** (window/main/SLRU structure and admission rule
verified against the W-TinyLFU design and Caffeine behavior; items marked
[approx] are implementation choices where the reference is silent or
concurrency-specific):

```
cap = 128; window_cap = max(1, floor(0.01*cap)) = 1        # [approx] rounding
main_cap = cap - window_cap = 127
protected_cap = floor(0.80*main_cap) = 101; probation = main - protected
sketch = Caffeine-style sketch (Section 3.2), recorded on every access

access(x):
  record sketch(x)                       # order per Section 3.2
  if x in window:     move x to window MRU; return HIT
  if x in protected:  move x to protected MRU; return HIT
  if x in probation:
      move x to protected MRU; return HIT
      if |protected| > protected_cap:
          demote protected LRU to probation MRU
  # miss: new entries always enter the window (unconditional)
  insert x at window MRU
  if |window| <= window_cap: return MISS
  candidate = window LRU; remove candidate from window
  if |main| < main_cap:
      insert candidate at probation MRU; return MISS
  victim = probation LRU                 # probation is non-empty when main
                                         # is full, since protected is capped
  if admit(candidate, victim):
      evict victim; insert candidate at probation MRU
  else:
      discard candidate                  # main unchanged
  return MISS

admit(c, v):                             # Caffeine rule, verified
  if sketch.estimate(c) > sketch.estimate(v): return True
  if sketch.estimate(c) >= 6:            # ADMIT_HASHDOS_THRESHOLD
      draw u from seeded counter-based RNG   # draw ONLY in this branch
      return (u & 127) == 0              # probability 1/128
  return False
```

Corrections vs the earlier draft: randomized admission is **not** a tie rule
and its probability does **not** increase with candidate estimate; it is
Caffeine's hash-DoS mitigation — a losing candidate with estimate >= 6 is
admitted with fixed probability 1/128. At cap=128 the window holds a single
entry, so FW is close to TinyLFU admission with a one-entry recency buffer;
this degeneracy at small cap is reported, not hidden, and is one reason the
cap=512 scale check (window 5) is informative. Segment sizes, the
probation-hit promotion, protected-overflow demotion to probation MRU, and
probation-LRU victim are reference-design behavior; window rounding,
recording every access (vs Caffeine's lossy read buffer), and the seeded
counter-based RNG replacing `ThreadLocalRandom` are [approx] choices,
recorded in the registry. Determinism: the RNG draws only in the branch
above, in access order, so a recorded seed reproduces every draw.

Unit tests required before freeze (Section 9): segment-size invariants after
every access on validation traces; probation hit promotes and demotes
exactly one entry on overflow; window hit never moves an entry to main;
admission truth table including estimate 5 (never randomized), estimate >=6
losing (seeded draw sequence reproduced), and strict-greater win; sketch
halving at exactly `10*cap` recorded increments with the sample counter not
advancing on fully saturated increments; cyclic rescue at ws=1.25*cap
(admission policies >> LRU). Failure of the cyclic test before freeze means FW is not a valid claim-set
member: the freeze does not proceed until FW is fixed, or the protocol is
amended and re-approved with FW removed and the claim renamed accordingly —
never silently kept, dropped, or dropped after results are seen (a
post-freeze fidelity failure makes the verdict INCONCLUSIVE, Section 11).

## 4. Oracle arms: diagnostic only (corrected)

- **A5 is renamed Oracle-Timed Diagnostic Reference** (formerly
  "oracle-trigger"). It applies the same relaxation magnitude/duration as A2
  at the true phase-transition times from workload-generator metadata. That
  information is **not available to any online controller**; A5 is not a
  candidate, not in `S_claim`, not in any gate, and not used for
  hyperparameter, candidate, or claim-set selection.
- **A5 is not a mathematical upper bound.** Perfect transition timing does
  not imply optimal relaxation: some transitions do not benefit from
  relaxation (small overlap change, scan onset, return to a known phase),
  the fixed magnitude/duration may be wrong for a given transition, and an
  online detector that triggers selectively, earlier, or not at all can
  outperform A5. What A5 establishes: the effect of A2's relaxation action
  when timing is perfect and unconditional. What it does not establish: the
  best achievable adaptive-admission gain, or that a detector capturing
  <100% of A5's gain is deficient. Descriptively, on the fast+mixed subgroup
  (Section 11, G3 estimand) the report shows A5's margin over each
  `p in S_claim`, the candidate's margin over each `p`, and the direct
  A5-minus-candidate difference. No single "capture ratio" against a
  selected comparator is reported, because there is no selected comparator;
  a ratio against the post-hoc strongest member would mix selection into a
  descriptive statistic. These A5 numbers are not gates and values implying
  the candidate beats A5 are possible and interpretable.
- Interface separation: online policies receive only the current request and
  their own state; the detector receives only past aggregates. A5 is
  constructed through a separate, explicitly flagged code path that takes
  transition times as an argument; a code audit check (Section 9) verifies no
  online policy can access generator metadata.
- **Oracle admission** (admit iff candidate is re-requested before the
  victim would be) is likewise a diagnostic reference, not a proven upper
  bound on admission quality (it is greedy per-decision, not globally
  optimal), never a candidate or claim-set member.

## 5. Drift detector (A2/A4 signals): bounded-state specification

Past-only, no shadow caches, **no trailing-window storage**: every signal is
an EWMA/CUSUM aggregate with O(1) state. A 500-request trailing window is
explicitly **not** used, because storing it would cost ~500 timestamps/
outcomes and break the Section 7 budget; EWMA time constants provide the
equivalent smoothing. All state below is charged in Section 7.

**Update order per access** (identical for A2/A3/A4; frozen):
1. Capture pre-record sketch estimate `est_pre(x)`; lookup hit/miss.
2. Detector per-access updates from `(hit, est_pre, ghost outcome)` only.
3. Record access in sketch (Section 3.2 order); admission decision with
   current `margin(t)`.
4. Every `B = 128` accesses (block boundary), evaluate trigger condition
   from detector aggregates; apply hysteresis/cooldown; possibly enter or
   exit relaxed mode. Minimum detection delay is therefore up to B accesses
   plus EWMA lag — reported as a design property, not hidden.

**Signals** (all EWMAs use `s += alpha*(obs - s)`, alpha frozen from
validation; suggested planning alphas in parentheses):

- **Hit-rate drop:** fast EWMA of hit indicator (alpha 1/256) vs slow EWMA
  (alpha 1/4096); signal `drop = slow - fast`. CUSUM accumulator
  `cusum = max(0, cusum + (slow - hit - k))` with reference `k` frozen.
- **New-key rate:** EWMA (alpha 1/512) of `1[est_pre(x) <= 1]`.
- **Bypass regret:** EWMA (alpha 1/512) over bypass events of whether the
  bypassed key is re-requested within `K = 2*cap` accesses, observed via the
  ghost buffer below; denominator EWMA of bypass events, so the signal is a
  rate, defined as 0 until the denominator EWMA exceeds a frozen floor.
- **Sketch saturation:** fraction of counters at 15, recomputed exactly at
  each sketch reset (scan of `d*w` counters, amortized O(d*w/(10*cap)) =
  O(1) per access at the frozen sizes) and held as one scalar between
  resets; plus EWMA of victim estimate at admission decisions.

**Trigger rule (form frozen; thresholds validation-chosen):** enter relaxed
mode at a block boundary iff `drop > theta_drop AND newkey > theta_new`
(primary form; leave-one-signal-out ablation mandatory), or the frozen
CUSUM variant if validation selection picks it — the selection rule and both
forms are registered before validation. Hysteresis: exit when
`drop < theta_exit < theta_drop` or after `T_relax` accesses, whichever
first. Cooldown: no re-trigger for `T_cool` accesses after exit. Relaxed
margin and base margin are validation-chosen from the A1 margin grid.
A3 (AIMD) uses the same aggregates: margin decreases additively when bypass
regret exceeds its frozen threshold, increases multiplicatively on
admission-waste (admitted entries evicted without a hit, tracked by one
counter pair — no per-entry field: waste is counted at eviction time from
whether the victim was ever hit, which requires one hit-flag bit per entry;
that bit is charged as per-entry metadata in Section 7 if A3 is the
selected candidate, and A3 is ineligible for selection if it breaks the
budget). A4 uses the same trigger to shorten the sketch halving interval.

**Bypass ghost buffer:** ring buffer, capacity `cap/4 = 32` entries, each
16 B: 8 B key hash (64-bit seeded hash), 4 B insertion timestamp (access
counter, modulo 2^32; traces are far shorter), 1 B flags (counted/regret
already recorded), 3 B reserved/padding charged anyway. On bypass, insert
(hash, now) overwriting the oldest entry (FIFO ring, head pointer in
controller state). On access, hash lookup scans the 32 entries (bounded,
charged to CPU); a match with age <= K records one regret event and sets the
counted flag so it cannot double-count; age > K is expired and ignored
(lazy expiration, no sweeper). Collisions: distinct keys with equal 64-bit
hash are indistinguishable — false-regret probability per lookup is
~32/2^64, negligible and stated; hash seed recorded. The buffer stores
hashes, never keys, and its capacity — not occupancy — is charged.

**Detector/controller state inventory** (logical bytes; f32 = 4 B, u32 = 4 B,
u16 = 2 B, i8/u8 = 1 B; every variable bounded by construction):

| Variable | Purpose | Type | Bytes | Row |
|---|---|---|---:|---|
| hit_fast, hit_slow | hit-rate EWMAs | 2 x f32 | 8 | detector |
| cusum | hit-drop CUSUM | f32 | 4 | detector |
| newkey_ewma | new-key rate | f32 | 4 | detector |
| regret_num_ewma, regret_den_ewma | bypass regret rate | 2 x f32 | 8 | detector |
| saturation_frac | sketch saturation at last reset | f32 | 4 | detector |
| victim_est_ewma | victim estimate trend | f32 | 4 | detector |
| waste_num_ewma, waste_den_ewma | A3 admission waste | 2 x f32 | 8 | detector |
| access_counter | timestamps, block boundaries | u32 | 4 | detector |
| block_counter | accesses since trigger evaluation | u16 | 2 | detector |
| thresholds thetas (drop/new/exit/cusum k) | frozen parameters held in state | 4 x f32 | 16 | detector |
| alphas (4) | EWMA constants held in state | 4 x f32 | 16 | detector |
| **Detector subtotal** | | | **78** | cap 128 (Sec. 7) |
| margin_current, margin_base, margin_relaxed | control knob | 3 x i8 | 3 | controller |
| mode (normal/relaxed), cooldown_active | hysteresis state | 2 x u8 | 2 | controller |
| relax_remaining, cooldown_remaining | timers (accesses) | 2 x u32 | 8 | controller |
| n_triggers | cost accounting | u32 | 4 | controller |
| ghost_head, ghost_count | ring buffer pointers | 2 x u16 | 4 | controller |
| T_relax, T_cool, B, K | frozen parameters | 4 x u32 | 16 | controller |
| **Controller subtotal** | | | **37** | cap 48 (Sec. 7) |

Detector quality reported directly: detection delay after true transitions
(analysis only, generator metadata post hoc), false triggers per 10k
requests in stationary/scan/cyclic, time-in-relaxed-mode fraction.

## 6. Cost accounting, primary metric, and estimand (red-team correction)

Costs are kept in separate ledgers. Only the trigger penalty enters the
primary metric, as an explicit preregistered penalty parameter — not as a
measured conversion of CPU or memory into hits.

**Per-trace adjusted hit rate.** For policy `q` on a trace of length `N`:

```
adjusted_hits(q)      = hits(q) - c_trigger * n_triggers(q)
adjusted_hit_rate(q)  = 100 * adjusted_hits(q) / N          [percent]
```

**Paired contrast.** For each `p in S_claim`, on the identical trace
(config `i` in family `f`, seed `j`):

```
delta_{p,f,i,j} = adjusted_hit_rate(candidate) - adjusted_hit_rate(p)   [pp]
```

Fixed policies (all of `S_claim`) have `n_triggers = 0`; only the candidate
is charged. Every contrast is paired on the same trace, and all contrasts
share the candidate term and the trace, so the `delta_p` are correlated
across `p` by construction; inference must preserve that correlation
(Section 8.2), not treat the contrasts as independent.

**Estimand (family-balanced).** The eight primary families F1–F8
(Section 8) are fixed strata of the design, not a random sample of families.
For each `p`:

```
theta_{p,f} = E[ delta_{p,f,i,j} ]   over configs i drawn from family f
                                      and seeds j, at cap=128, N=30,000
theta_p     = sum_{f=1..8} w_f * theta_{p,f},   w_f = 1/8 for every f
```

`theta_p` is the primary estimand for contrast `p`. The balanced weights are
part of the claim: each family counts equally regardless of how many configs
or seeds it ends up with, so adding configs (Section 8.1) or losing a trace
cannot silently reweight the claim toward easier families. The estimator
mirrors the estimand exactly:

```
dbar_{p,f,i}   = mean_j delta_{p,f,i,j}                  (config mean)
theta_hat_{p,f} = mean_i dbar_{p,f,i}                    (family mean of config means)
theta_hat_p    = (1/8) * sum_f theta_hat_{p,f}
```

With equal configs per family and equal seeds per config this coincides
numerically with the old unweighted trace mean; the definition, not the
coincidence, is what is preregistered, and it stays correct if counts ever
differ. Subgroup and per-family estimands use the same construction:
fast+mixed (G3) is `(theta_{p,F1} + theta_{p,F3})/2`; safety (G4) uses each
`theta_{p,f}` separately. The held-out family (G5) is a separate estimand
outside `w_f` (Section 8), never folded into `theta_p`.

**Primary quantity.** There is no single primary delta. The primary quantity
is the vector `(theta_p)_{p in S_claim}`, summarised by `min_p theta_p`,
with simultaneous bounds over all components (Sections 8.2, 11). Reporting
only the margin over a validation-selected or weakest member is prohibited
(Section 15).

- `c_trigger = 5` hit-equivalents per relaxation trigger (primary). A3 has
  no discrete triggers; its margin changes are counted as
  trigger-equivalents in blocks of one change per detector window, defined
  exactly in code before freeze, so A3 is not exempt from switching cost.
- Justification and limits of `c_trigger`: it is a sensitivity parameter
  representing unmodeled mode-switch disruption (state disturbance, control
  churn), chosen at 5 because a single-cache margin change transfers no state
  (vs 25 in the shadow-controller protocol, where switching discarded expert
  state). It is **not** derived from measured CPU time and must not be
  described as such. Sensitivity at `c_trigger in {0, 25}` is always
  reported for the full vector `(theta_hat_p)` and `min_p`; the verdict is
  governed by `c_trigger = 5` alone (Section 11): passing only at 0 is not
  PASS, and the `c_trigger = 25` result cannot overturn a verdict at 5 in
  either direction.
- **Detector CPU overhead:** measured ns/request (Section 7), gated
  separately (G6), never converted to hit-equivalents.
- **Metadata overhead:** measured bytes (Section 7), gated separately (G6),
  never converted to hit-equivalents.
- **Other operational costs** (energy, tail latency, implementation
  complexity) are not modeled; listed as limitations, not silently folded in.

## 7. Metadata and overhead accounting (corrected)

Cache **data** and **incremental metadata** are reported separately. The
previous draft's single "total <= sketch + cap entries + ghost" bound mixed
the two and contradicted the exact-count baseline; it is replaced by:

- **Cache data:** `cap` entries for every policy, reported separately and
  not gated. Key/value storage and the bookkeeping common to every policy
  (entry key reference, LRU prev/next links, segment tag where applicable)
  are **common cache structure**, excluded from incremental metadata and
  identical in the accounting model for all policies; any field a policy
  needs beyond that common structure is incremental and counted below.
- **Accounting model (closed and measurable):** metadata is counted in a
  frozen logical byte model, not Python object sizes. Every state component
  of the candidate must appear in exactly one row of the table below; a
  component not in the table is a protocol deviation. Sizes are asserted by
  unit tests against the implementation's declared structures (array lengths,
  buffer capacities, scalar field counts), and the measured row values are
  reported per policy. Capacities, not current occupancy, are charged.
- **Incremental metadata budget for the candidate (gate G6), cap=128:**

  | Component | Frozen size rule | Bytes at cap=128 |
  |---|---|---:|
  | CMS sketch counters | `d*w` 4-bit counters = `4*512*0.5` | 1,024 |
  | Sketch state | sample counter u32, reset period u32, 4 hash seeds u32, width/depth/cap scalars: declared, hard cap | <= 32 |
  | Bypass ghost buffer | capacity `cap/4`=32 entries x 16 B (8 B key hash + 4 B timestamp + 1 B flags + 3 B padding, Section 5) | 512 |
  | Detector aggregates | Section 5 inventory, actual 78 B, hard cap | <= 128 |
  | Controller state | Section 5 inventory, actual 37 B, hard cap | <= 48 |
  | RNG state | counter-based seeded RNG only (seed u64 + draw counter u64 + declared scalars); a general-purpose RNG with larger state may not be used unless amended before freeze | <= 32 |
  | Per-entry extra fields | A2/A4 add **none** beyond common cache structure; A3's hit-flag bit, if A3 is selected, is charged `cap` bits = 16 B here and must fit the total | 0 (A2/A4) |
  | **Total incremental metadata** | sum of rows above | **<= 1,776** |

  The gated bound is therefore **<= 1,776 B at cap=128**, exactly the sum of
  the row caps (1,024+32+512+128+48+32+0); there is no unallocated remainder.
  This corrects the earlier <=1,856 B table, which omitted sketch state
  (sample counter, hash seeds) entirely and over-allocated detector/
  controller/RNG rows relative to the now-specified Section 5 inventory
  (78 B detector, 37 B controller). The detector as specified in Section 5
  fits with headroom; no trailing-window storage is used or permitted.
  General formula, frozen: `2*w + 16*(cap/4) + 240` bytes, with `w` from
  Section 3.2 (e.g. cap=512: w=2,048, bound = 4,096+2,048+240 = 6,384 B).
  If implementation needs more detector/controller/RNG state than its row
  cap, or any per-entry field, the design must be amended and re-approved
  before freeze; exceeding a row cap or the total fails G6. Claim-set metadata is accounted
  in the same model: TinyLFU-LRU (paper) = sketch counters 1,024 B +
  doorkeeper 128 B + sketch state <=32 B at cap=128; W-TinyLFU-FW =
  Caffeine-style sketch 1,024 B + sketch state <=32 B + RNG <=32 B +
  segment-size scalars; each A1(m) = candidate sketch rows only (1,056 B).
- **Claim-set baselines:** TinyLFU-LRU and W-TinyLFU-FW/AW metadata accounted the same
  way. A0/Aged LFU exact ghost counts are **unbounded** (grow with distinct
  keys); their measured distinct-key count and bytes are reported as a
  finding, and they are exempt from the candidate bound precisely because
  they are claim-set members, not candidates — this asymmetry is stated
  wherever overhead is compared, and (for A0) wherever a margin over A0 is
  reported: beating or losing to an unbounded-metadata policy is a different
  statement from beating a bounded one, in both directions.
- **CPU:** wall-clock ns/request per policy on identical traces, median of
  >= 5 repeated runs, same machine, warm-up excluded; ratio vs A1(0) (same
  sketch, no detector; the margin value does not affect the code path) is
  the gated quantity (G6: <= 1.2x), ratio vs A0 and vs the previous
  5-shadow controller reported for context only.
- **Switching:** triggers/10k requests, time-in-relaxed-mode fraction,
  false-trigger rate in stable families (gated in G6).

## 8. Workloads, splits, and sample size

Paired traces: every policy (candidate, every `p in S_claim`, diagnostics)
sees the identical trace per (config, seed). Primary scale cap=128,
N=30,000 (comparability with previous labs); scale check cap=512, N=100,000
on a preregistered subset, reported separately with the same `min_p`
reporting over `S_claim`, not in primary gates and unable to rescue a
primary FAIL or INCONCLUSIVE.

**Exactly eight primary held-out families (F1-F8), 4 configs each = 32
configs at the base design.** These families are the fixed strata of the
estimand (Section 6, `w_f = 1/8`); this list is exhaustive for the primary
held-out set and no other family enters GP/G3/G4. Parameter ranges are
frozen in the config registry; the 4 configs per family are distinct
parameter combinations, listed in the registry before freeze. Config
additions under Section 8.1 add one config to **each** of F1–F8 per block of
8, so strata stay balanced by construction; the balanced estimand would
keep `w_f = 1/8` even if they did not.

| ID | Family | Parameter space (4 configs drawn as frozen combinations) |
|---|---|---|
| F1 | Fast drift | phase_len {500,1000,2000}, overlap {0,0.25} |
| F2 | Slow/overlap drift | phase_len {5000,10000}, overlap {0.5,0.75} |
| F3 | Mixed regimes | random stationary/drift/scan/bursty/cyclic segment sequences, segment-length and mix proportions varied |
| F4 | Scan pollution | scan_frac {0.1,0.3,0.5} over Zipf hot set, hot-set size varied |
| F5 | Cyclic | working-set/cap {1.25,2,4}, background fraction varied |
| F6 | Stationary Zipf | alpha {0.8,1.0,1.2}, background fraction varied |
| F7 | Bursty temporal | burst length / inter-burst gap / burst hot-set size varied |
| F8 | Returning ABAB | phase_len {2500,5000}, overlap {0,0.25} |

Gate mapping is by these IDs only: G3 subgroup = F1+F3 with estimand
`(theta_{p,F1}+theta_{p,F3})/2` for each `p`; G4 safety families = F6, F4,
F5 respectively for stationary/scan/cyclic, with the -1.0pp floor applying
to `min_p theta_{p,f}` for each of F1–F8 (Section 11). **Uniform** is a
no-signal control run on validation and reported descriptively on a separate
control set; it is not a ninth primary family, not in the 32 configs, has no
weight in `theta_p`, and enters no gate. The held-out family (below) is
likewise separate from F1–F8 and from `theta_p`: its estimand is the equally
weighted mean over its two subfamilies (gradual hotspot migration, diurnal
two-hotspot alternation), 2 configs x 12 seeds per subfamily = 48 traces at
the base design, config-mean based like Section 6.

Splits disjoint by config **and** seed, fresh seeds throughout; seed streams
independent across configs; no reuse of previous labs' held-out seeds for
tuning:

- **Validation:** all hyperparameters, candidate base/relaxed margins,
  detector thresholds, primary-candidate selection (A2 vs A3), and the
  variance/covariance estimates for the Section 8.1 design calculation.
  Validation does **not** select, drop, or rank `S_claim` members for
  gating, and does not select an A1 margin for the claim (all five are in
  `S_claim`).
- **Held-out test:** unseen parameter combinations within the families above.
- **Held-out family:** gradual hotspot migration + diurnal two-hotspot
  alternation with unequal phase lengths; never inspected until the frozen
  evaluation.

### 8.1 Power: joint `min_p` gate-pass probability (red-team correction)

Traces sharing a config are correlated: seeds vary sampling noise, but the
config determines the regime, so the config is the effective independent unit
for generalisation within a family. For a single contrast the planning model
is unchanged: paired delta for trace `j` in config `i`,
`delta_ij = mu + a_i + e_ij`, intraclass correlation
`rho = Var(a)/(Var(a)+Var(e))`, design effect `DEFF = 1+(m-1)*rho` for `m`
seeds per config, `ESS = (configs*m)/DEFF`, `SE = SD/sqrt(ESS)`. What changes
is that this single-contrast calculation no longer describes the gate.

**The gate is joint.** GP PASS requires `min_p theta_hat_p >= +1.0pp` **and**
every simultaneous lower bound above 0 (Section 11). Therefore

```
P(GP PASS) <= min_p P(contrast p alone passes its two conditions),
```

with equality only in degenerate cases. The previous revision's table is
retained below **only as a marginal upper bound** for one contrast at a
time; it is not the power of this protocol, and quoting it as such would
repeat the red-team blocker in power form. Marginal calculation, as before:
under `theta_hat ~ N(mu, SE^2)`, point-plus-CI conditions hold iff
`theta_hat > max(1.0, q*SE)` where `q` is now the simultaneous max-t
critical value (Section 8.2, `q > 1.96`, data-dependent; planning range
roughly 2.4–3.0 for 8–9 correlated contrasts). At the designs considered,
`q*SE` is close to but typically below 1.0, so the point condition
`min_p theta_hat_p >= 1.0` is usually binding — but this must be checked with
validation SEs per contrast, because a contrast with larger SD (e.g. vs A0
or FW) can make its lower bound binding even when its point estimate passes.
Exact consequence, unchanged and unavoidable: **if `min_p theta_p = 1.0pp`
exactly, P(GP PASS) is at most 50% at any sample size** — in fact below 50%
unless the binding contrasts are perfectly correlated, because the minimum of
several noisy estimates centred at 1.0 falls below 1.0 more than half the
time. No design can be "80% powered to pass at `min_p theta_p = 1.0`"; power
is stated at a design effect above the threshold. The threshold is not moved
to fix this.

Marginal upper-bound table (one contrast, SD = 2.6pp planning value from the
previous lab, 32 configs x 12 seeds, `q = 1.96` as in the previous revision;
simultaneous `q` makes the true marginals slightly worse):

| rho | ESS | SE | mu=1.0 | mu=1.25 | mu=1.47 | mu=1.75 | mu for 80% | mu for 90% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.2 | 120 | 0.24 | 0.50 | 0.85 | 0.98 | >0.99 | 1.20 | 1.30 |
| 0.3 | 89 | 0.28 | 0.50 | 0.82 | 0.96 | >0.99 | 1.23 | 1.35 |
| 0.5 | 59 | 0.34 | 0.50 | 0.77 | 0.92 | 0.99 | 1.28 | 1.43 |

Reading, corrected: even marginally, 32x12 is adequate only if a contrast's
true margin is near +1.47pp; jointly, GP power is lower, by an amount that
depends on the correlation matrix across contrasts. Correlations are
expected to be strongly positive (shared candidate, shared traces, similar
A1 margins), which helps: the effective number of independent contrasts is
below `|S_claim|`. But "expected" is not a number. Two further honest
constraints: (a) the design effect is now about `min_p theta_p`, and the
shadow controller's +1.47pp was against Admission-LRU only — if TinyLFU-LRU,
FW, or a static margin is stronger than A0 on these families, the true
`min_p theta_p` may be well below 1.25pp or below 1.0pp, in which case no
config count within budget makes PASS likely and the honest outcomes are
FAIL or INCONCLUSIVE; (b) overall PASS also requires G3–G6, so GP power is
itself an upper bound on PASS probability.

**Design effect and adaptation rule (pre-freeze, validation only).** The
design effect is fixed at **`min_p theta_p = mu_design = 1.25pp`** (above the
bar; not assumed to equal the shadow controller's margin over A0, for the
reason above). Before held-out generation, using validation only:

1. Estimate the covariance matrix of config-mean contrast vectors
   `(dbar_{p,f,i})_{p in S_claim}` from validation configs, centred within
   family and **pooled across families** (a per-family covariance with
   4–8 configs would be singular at `|S_claim|` = 8–9; pooling assumes a
   common config-level covariance for planning only — the gated inference
   in Section 8.2 makes no such assumption). Shrink the pooled covariance
   toward its diagonal and report predicted power under no shrinkage,
   the chosen shrinkage, and the diagonal (independence) case; the smallest
   predicted probability governs, so covariance-estimation optimism cannot
   shrink the design. Implied SE_p for a candidate design (`n_f` configs
   per family, `m = 12` seeds) follows the Section 8.2 variance formula.
2. Planning simulation (a design calculation on validation estimates, not an
   experiment and not evidence): draw `theta_hat` vectors from a multivariate
   normal with mean set by scenario and covariance from step 1, apply the GP
   rule with planning `q` from the same correlation matrix (max-|t|
   quantile), and estimate P(GP PASS). Two scenarios, both with
   `min_p theta_p = 1.25pp`: (i) all `theta_p = 1.25pp` (equal margins,
   typically the hardest for the minimum); (ii) validation-estimated margin
   pattern shifted so its minimum is 1.25pp. The smaller predicted
   probability governs.
3. Starting from 32 configs (4/family), add whole family-balanced blocks of
   8 configs x 12 seeds until predicted P(GP PASS) >= 0.80 in both scenarios,
   or a cap of **64 configs** (8/family) is reached. Seeds per config stay
   at 12: at fixed trace count, configs beat seeds under clustering, and
   configs per family are also what the stratified bootstrap needs
   (Section 8.2).
4. If the cap binds, the achieved predicted probability is recorded in the
   registry and stated in reporting; no 80% claim is made. Whether to raise
   the cap, accept the lower predicted probability (and the higher
   INCONCLUSIVE risk), or change the claim itself is an explicit approval
   decision (Section 14, D4) — it may not be resolved by quietly reverting
   to a single comparator or a non-inferiority rule.
5. No sample-size change after held-out generation or results, for any
   reason. The planning simulation, its inputs, and its result are frozen in
   the registry with the design.

Per-family precision is weaker and stated honestly: 4 configs x 12 seeds per
family at the base design (8/family at the cap), ESS ~7–15 per family at the
base design, family SE ~0.7–1.0pp at SD=2.6pp (within-family SD expected
smaller; validation estimates it). G4 is therefore a point-estimate rule on
`min_p theta_hat_{p,f}` (Section 11); per-family margins for every `p` are
reported, but a wide family interval alone does not convert a point-estimate
pass into INCONCLUSIVE — see the coherence note in Section 11. Note the
direction of the G4 correction: `min_p` per family is stricter than the old
single-comparator rule, so G4 failures against a family-specialist policy
(e.g. a margin that is best only in stationary workloads) are real failures
of H3, not artefacts to be explained away.

### 8.2 Inference: stratified cluster bootstrap, simultaneous max-t

Inference must match the estimand: families are fixed strata with weights
`w_f = 1/8`, configs are the resampling unit within each family, and all
contrasts `p in S_claim` are inferred jointly. The previous unstratified
config bootstrap is withdrawn: it resampled the family mix itself, so its
intervals targeted a random-family-mixture estimand that this protocol does
not claim.

**Point estimates and analytic SEs.** `theta_hat_p` as in Section 6. With
`n_f` configs in family `f` and `s_{p,f}^2` the sample variance of config
means `dbar_{p,f,i}` within family `f`:

```
Var_hat(theta_hat_p) = sum_f w_f^2 * s_{p,f}^2 / n_f,   w_f = 1/8
SE_p = sqrt(Var_hat(theta_hat_p))
```

Config-mean variance already contains seed noise averaged over `m = 12`
seeds; no separate seed-level term is added. Family and subgroup SEs use the
same formula restricted/reweighted to the relevant families.

**Stratified cluster bootstrap (primary, gated).**

- Resample configs **with replacement within each family separately**,
  `n_f` configs per family per resample, keeping all 12 seeds of a resampled
  config together. Family proportions and weights therefore never change
  across resamples.
- The **same** resampled config set is used for the candidate and for every
  `p in S_claim` within a resample, so cross-contrast correlation (shared
  candidate, shared traces) is preserved in the joint bootstrap distribution
  of `(theta_hat_p^*)_{p in S_claim}`.
- 20,000 resamples, fixed bootstrap seed recorded in the registry.
- Simultaneous max-t critical value: for resample `b`,
  `T_b = max_p |theta_hat_{p,b}^* - theta_hat_p| / SE_p`, and `q` is the
  95th percentile of `{T_b}`. Simultaneous 95% bounds for every contrast:
  `L_p = theta_hat_p - q*SE_p`, `U_p = theta_hat_p + q*SE_p`. These have
  approximate familywise 95% coverage for the vector `(theta_p)` jointly;
  `q` is reported, and is expected to exceed 1.96 — using 1.96 per contrast
  would understate multiplicity and is prohibited for the gated bounds.
  (Two-sided bounds are used for both GP directions; this is conservative
  for each one-sided decision and is not loosened to one-sided quantiles.)
- Degenerate case: if some `SE_p = 0` (all config means identical), that
  contrast contributes 0 to `T_b` when its bootstrap deviation is 0 and the
  bounds collapse to the point estimate; this is recorded if it occurs.
- Per-family and subgroup margins are reported for every `p` with
  descriptive stratified-bootstrap intervals (same resamples, unadjusted
  across `p`, labelled descriptive). Only the simultaneous bounds on
  `theta_p` are gated.

**Small-strata limitation, stated plainly.** At the base design each stratum
has only 4 configs (8 at the cap), so within-family resampling is coarse and
both `s_{p,f}^2` and the bootstrap distribution are noisy; max-t bounds are
approximate, not exact, and may undercover. This is a reason the adaptation
rule adds configs (Section 8.1) and a stated limitation (Section 13), not a
reason to pool families (which would change the estimand) or to revert to
trace-level inference (which would ignore clustering). Sensitivity analyses
below check the SEs by a different route.

**Sensitivity analyses (reported, not gated, cannot rescue).** Per contrast
`p`: (a) stratified cluster-robust (CR2) t interval for `theta_p` with
family fixed effects and config-level degrees of freedom (Satterthwaite);
(b) random-effects estimate with config intercepts nested in families,
reweighted to `w_f = 1/8` so it targets the same estimand; (c) Wilcoxon
signed-rank on config-mean deltas within families, reported descriptively
only (it targets a different estimand under clustering and has no verdict
role). The preregistered simultaneous bootstrap bounds govern GP. A
sensitivity interval that materially contradicts the primary bounds for the
binding contrast (e.g. CR2 interval entirely below 0 while GP passes, or
entirely above +1.0pp for a contrast whose simultaneous upper bound is below
+1.0pp) does not flip the verdict by cherry-picking; it is reported as a
coverage warning and downgrades a PASS to INCONCLUSIVE, because the two SE
routes then disagree about the quantity the verdict rests on. Sensitivities
can never upgrade FAIL or INCONCLUSIVE to PASS. No optional stopping; no
additional contrasts enter GP after freeze.

## 9. Implementation and validation plan

New code in `workspace/admission-first-memory-lab/`; previous directories
untouched. Staged, each stage gated:

1. **Replica check:** A0 reproduces previous Admission-LRU hit counts exactly
   on previous traces (read-only import). Mismatch = stop.
2. **Unit tests:** cyclic rescue (admission >> LRU at ws=1.25*cap, incl.
   W-TinyLFU-FW tie handling), scan resistance, stationary sanity
   (TinyLFU-LRU >= LRU), tie determinism under recorded RNG seed, CMS error
   vs exact counts, metadata bound assertions (Section 7), no-future-info
   audit (online policy/detector interfaces cannot access generator metadata;
   A5 path explicitly flagged).
3. **Smoke:** small N, all policies, registry writing, overhead measurement.
4. **Validation sweep + candidate selection + design calculation + freeze**
   (Sections 8.1, 10). `S_claim` membership is frozen here by the rules of
   Section 3.1 (AW by unit-test readiness only); validation results do not
   select or drop members.
5. **Held-out evaluation:** one-time frozen run (Section 10).
6. **Report:** verdict vs gates, the full `(theta_hat_p, L_p, U_p)` table
   over `S_claim`, per-family `min_p` tables, ablations, overhead,
   falsification checklist (Section 12) answered one by one (Section 15).

Ablations (exploratory unless stated): admission {none, A1(-2..+2) all five static margins, A2, A5} x eviction {LRU, SLRU, Aged LFU} x sketch {exact, CMS, none};
full factorial on validation, preregistered subset (admission x eviction at
CMS) on held-out. Detector leave-one-signal-out. A4 vs A2. Ghost buffer
{0, cap/4, cap}. Relaxation magnitude/duration sensitivity on validation
only; held-out reports the frozen point plus `c_trigger` sensitivity.

## 10. Reproducibility and one-time held-out evaluation (corrected)

- **Hashing:** SHA-256 over (a) the full code tree (sorted relative paths +
  file contents), (b) canonical JSON of the frozen config (sorted keys,
  no whitespace variance), (c) seed lists per split, (d) each generated
  trace file, (e) environment record (interpreter/framework versions, OS,
  CPU model), (f) the frozen `S_claim` membership list with the AW
  unit-test record and the A0-inclusion decision, (g) the Section 8.1
  planning-simulation inputs and result, (h) the bootstrap seed and
  resample count. Hashes written to `registry.json` at freeze time, before
  held-out traces are generated. Any later change to `S_claim` membership,
  weights `w_f`, gate thresholds, or the inference procedure is a new
  protocol version requiring re-approval and fresh held-out configs/seeds;
  it is never an in-place edit.
- **Separation:** validation configs/seeds and held-out configs/seeds are
  disjoint and listed in the registry; held-out family parameters are sealed
  in the frozen config and not inspected, plotted, or summarized before the
  frozen run. Anyone tuning after seeing held-out output invalidates the
  confirmatory claim.
- **One-time evaluation:** held-out traces are generated from the frozen
  config/seeds, hashes verified against the registry, then the frozen
  simulation + analysis scripts run once, producing raw per-trace CSV,
  aggregated JSON, and plots. 
- **Failure handling:** if a bug is found after held-out results are seen,
  the run is downgraded to exploratory; a confirmatory rerun requires fresh
  held-out configs and seeds under a new freeze hash, with the failed run
  preserved and reported. Silent reruns on the same held-out set are
  prohibited. Infrastructure failures before any result is produced (crash
  with no output) may be rerun identically, logged in the registry.
- **Determinism:** all RNGs seeded from registry seeds; randomized admission
  draws recorded per policy; rerunning the frozen scripts on the frozen
  traces must reproduce identical hit counts (checked on validation).

## 11. Gates and verdict rules (red-team correction, jointly coherent)

All deltas are paired, cost-adjusted at `c_trigger=5` unless stated, on
held-out traces, with the family-balanced estimand of Section 6 and
simultaneous bounds of Section 8.2. Gate IDs G3–G6 keep their previous
meanings; the previous G1, G2, and G7 are **retired and merged** into the
single performance gate GP, because superiority over every member of
`S_claim` is one joint statement, not three separable ones. Any reference to
G1/G2/G7 in earlier drafts or appendices is superseded by GP.

**Gate GP — Performance (superiority over `S_claim`), three-state.**
Let `theta_hat_p`, `L_p`, `U_p` be as in Sections 6 and 8.2 for every
`p in S_claim`:

- **GP PASS** iff `min_p theta_hat_p >= +1.0pp` **and**
  `min_p L_p > 0`.
- **GP FAIL** iff there exists `p in S_claim` with `U_p < +1.0pp`
  (simultaneous evidence that the margin over that member is below the bar).
- **GP INCONCLUSIVE** otherwise: e.g. `min_p theta_hat_p < +1.0pp` but every
  `U_p >= +1.0pp` (cannot rule out the bar for any member), or
  `min_p theta_hat_p >= +1.0pp` but some `L_p <= 0` (sized point estimates,
  direction not simultaneously established).

These three states are exhaustive and mutually exclusive: GP PASS requires
every `U_p >= theta_hat_p >= +1.0pp`, so it cannot coincide with GP FAIL.
Note exactly what GP PASS does and does not establish: point-estimate margin
at least +1.0pp over **every** claim-set member, and simultaneous evidence
each true margin is positive. It does **not** establish
`theta_p >= +1.0pp` for all `p` in the inferential sense (that would require
`min_p L_p >= +1.0pp`, a far stricter bar the design is not powered for and
which no earlier draft required either); reporting must use the Section 3.1
claim wording, not the stronger paraphrase. Symmetrically, GP FAIL is
evidence against the +1.0pp bar for at least one named member, with
familywise error control from the simultaneous bounds; the blocking member
`p` is always named. The width of the simultaneous bounds makes
INCONCLUSIVE, not FAIL, the outcome when the true minimum margin is near
the bar — that asymmetry is intentional and is the price of an honest
three-state rule.

| Gate | Rule | Rationale |
|---|---|---|
| GP performance | three-state rule above: PASS iff `min_p theta_hat_p >= +1.0pp` and `min_p L_p > 0`; FAIL iff some `U_p < +1.0pp`; else INCONCLUSIVE | The claim is superiority over every fixed policy in `S_claim`, including all five static margins and the faithful baselines. No member can be beaten "on average" or skipped. Power per Section 8.1 (joint, not marginal). |
| G3 target regimes | `min_p (theta_hat_{p,F1}+theta_hat_{p,F3})/2 >= +2.0pp` (point estimates) | Mechanism must work where aimed, against every claim-set member, not only a selected one; prior controller gained +6.95/+3.43 there vs Admission-LRU, so +2 is a conservative fraction. Descriptive intervals reported. |
| G4 safety | for every family `f`, `min_p theta_hat_{p,f} >= -1.0pp`, and for F6/F4/F5 (stationary/scan/cyclic) `min_p theta_hat_{p,f} >= -0.5pp` (point estimates) | Relaxation must not break any regime relative to **any** claim-set member, including a family specialist. Margins reflect per-family precision limits (Section 8.1). |
| G5 generalisation | held-out-family estimand (Section 8): `min_p theta_hat_p^{HF} >= 0pp`, and no held-out-family config with `min_p` config-mean margin `< -2pp` | No overfitting to jump-drift families, against every claim-set member. |
| G6 overhead | CPU <= **1.2x A1(0)** ns/request; candidate incremental metadata <= Section 7 bound; median false triggers <= **2 per 10k** requests in stationary/scan/cyclic | Gain must not be bought with unbounded state or detector churn. CPU/metadata gated directly, not converted to hits. |

Coherence checks: GP prevents passing against a weak or favourably selected
comparator — the strongest held-out member binds, with multiplicity handled
simultaneously. G3 prevents passing on off-target regimes. G4/G5 bound
downside against every member, per family. G6 bounds cost in native units.
Achievability is **not** asserted: GP is harder than the previous gates, the
true `min_p theta_p` is unknown (Section 8.1), and FAIL/INCONCLUSIVE are
live outcomes that the design must be willing to produce. Thresholds
(+1.0pp, +2.0pp, -1.0/-0.5pp, 0pp, -2pp, 1.2x) are unchanged from the
previous revision; only their scope widened from one selected comparator to
`min_p` over `S_claim`.

**Overall verdict (applied in this order):**

- **FAIL** if any of: GP FAIL; or G3 violated; or G4/G5 violated on point
  estimates; or G6 violated; or the A5 diagnostic reference shows relaxation
  cannot help (Section 12) and GP is not PASS. The failing gate and, where
  applicable, the blocking member `p` and family are named.
- **PASS** if GP PASS and G3–G6 all hold, with no Section 8.2 coverage
  warning downgrading it and no protocol deviation.
- **INCONCLUSIVE** otherwise, specifically including: GP INCONCLUSIVE with
  no conclusive G3–G6 failure; a Section 8.2 sensitivity contradiction
  downgrading an otherwise-PASS; baseline fidelity failure discovered after
  freeze affecting any `S_claim` member; or any post-freeze protocol
  deviation. INCONCLUSIVE names the exact unresolved gate/member and what
  evidence would resolve it; it is not a soft PASS and thresholds do not
  move. In particular, GP INCONCLUSIVE may not be resolved by dropping the
  blocking member, switching to the validation-selected comparator, pooling
  families, using unadjusted intervals, or redefining the claim as
  non-inferiority after results are seen — each of those is a new protocol.

  Coherence notes: (a) `c_trigger` sensitivity does not create verdicts:
  GP is evaluated at `c_trigger=5`; the `c_trigger=0` and `25` vectors are
  reported, and "would pass at 0" is a finding about switching cost, not a
  PASS, while GP FAIL at 5 remains FAIL even if it would pass at 0.
  (b) G4 remains a preregistered point-estimate rule: at 4–8 configs per
  family, an interval-based safety rule would trigger INCONCLUSIVE almost
  regardless of observed safety, making PASS near-unreachable for a reason
  unrelated to the data. Per-family margins for every `p` and descriptive
  intervals are reported and their width is a stated limitation
  (Sections 8.1, 13), not a post-hoc verdict trigger. (c) GP's lower bounds
  are against 0, not +1.0pp, mirroring the previous G1+G2 structure; the
  correction widened scope to all members and simultaneous bounds, and did
  not silently raise the inferential bar to `L_p >= +1.0pp`.

## 12. Falsification checklist

Each item names the blocking member/family where applicable; "the candidate
failed" without naming against whom is not an acceptable report.

- **A5 margin over every `p in S_claim` < +1pp on fast+mixed**
  (`min_p` A5 subgroup margin < +1pp): A2's relaxation action, even
  perfectly timed, does not help; H1 false for this action (not for every
  conceivable relaxation magnitude/duration); admission-first direction
  stops.
- **Candidate captures little of A5's subgroup margin, or false triggers
  break G4/G6:** detection/selectivity is the bottleneck; H2 false at this
  signal set. (A5 comparisons are descriptive per member; A5 is not an
  upper bound, Section 4.)
- **Some static margin A1(m) within 1.0pp of candidate**
  (`theta_hat_{A1(m)} < +1.0pp`, GP not PASS): adaptivity over static
  admission not established; H4 false or unresolved per GP's state;
  recommend static margin tuning. This holds even if the candidate beats
  A0, TinyLFU-LRU, and FW by more than +1.0pp.
- **Gain vs A0 but not vs TinyLFU-LRU or W-TinyLFU-FW (or AW if in
  `S_claim`):** previous baseline was weak; H5 false; finding becomes
  "implement TinyLFU properly."
- **Gain vs bounded-metadata members but not vs A0:** exact-count admission
  is not beaten. If A0 is in `S_claim`, this is GP not-PASS and may not be
  dismissed by A0's unbounded metadata after the fact; the
  bounded-vs-unbounded distinction belongs in the pre-freeze D1 decision
  (Section 14) and in interpretation, not in verdict revision.
- **GP passes only at `c_trigger=0`, or CPU/metadata gates fail:** overhead
  eats the effect; not a practical improvement.
- **Held-out family negative vs some member (G5 fails):** overfits
  jump-drift; no generalisation claim.
- **A family-specialist member beats the candidate beyond G4 floors in its
  family:** H3 false for that regime, even if `theta_p` overall is large;
  the balanced estimand does not average away a safety failure.
- **Transition penalty unchanged while hit rate rises:** gain is not from the
  claimed mechanism; interpretation must change even if gates pass.
- **A4 matches A2:** active ingredient is sketch aging, not admission
  relaxation; hypothesis revised, not confirmed.

## 13. Remaining scientific limitations

- Synthetic workloads only; no real traces, prefix contiguity, variable item
  sizes/costs, concurrency, or transfer costs. No LLM-serving claim.
- Single primary scale (cap=128, N=30,000); cap=512 check is secondary and
  cannot rescue a primary FAIL or INCONCLUSIVE.
- Claim scope is exactly `S_claim` as frozen (Section 3.1): not every fixed
  policy, not the strongest possible fixed policy, and — unless AW is in
  `S_claim` — not full W-TinyLFU. A PASS would be "beats every member of
  `S_claim` [named] by the GP rule," nothing broader.
- GP PASS establishes point-estimate margins >= +1.0pp over every member
  with simultaneous lower bounds > 0; it does not prove true margins
  >= +1.0pp (Section 11). Any summary that omits this distinction overstates
  the result.
- Per-family safety precision is limited by config-level clustering
  (Section 8.1); G4 is a point-estimate `min_p` rule, with descriptive
  intervals reported.
- Stratified bootstrap strata are small (4 configs/family at base, 8 at the
  cap): simultaneous max-t bounds are approximate and may undercover;
  CR2/random-effects sensitivities check the SE route and can downgrade PASS
  to INCONCLUSIVE (Section 8.2), but cannot make small strata exact.
- Joint GP power is below every marginal power and depends on the
  cross-contrast correlation matrix estimated on validation; the Section 8.1
  planning simulation is a normal approximation on those estimates, not a
  guarantee. Overall PASS probability (GP + G3–G6) is lower still.
- `c_trigger=5` is a preregistered penalty parameter, not a measured cost;
  conclusions are conditional on the {0,5,25} sensitivity pattern.
- If W-TinyLFU-AW is omitted, the strongest known admission baseline is
  represented only in fixed-window form; a PASS would be "beats every member
  of `S_claim` including W-TinyLFU-FW," not "beats full W-TinyLFU."
- Detector signals and workload families are designer-chosen; held-out family
  mitigates but does not eliminate family-selection bias. The balanced
  weights `w_f = 1/8` are a design choice about what "overall" means, not a
  claim that real workloads mix families equally.
- A0's unbounded exact-count metadata makes overhead comparison asymmetric by
  design; stated wherever compared. Including A0 in `S_claim` tests the
  candidate against an undeployable-metadata policy; excluding it narrows
  the claim. Either choice is legitimate only if made before freeze
  (Section 14, D1).
- Energy, tail latency, and implementation complexity are unmodeled.
- Gate-pass power is at most 50% at a true `min_p theta_p` of exactly
  +1.0pp by construction (Section 8.1); the design is powered at
  `mu_design=1.25pp` for the minimum margin, subject to the config cap.
- W-TinyLFU-FW at cap=128 has a one-entry window; conclusions about the
  window mechanism at this scale are correspondingly weak.
- TinyLFU-LRU (paper) doorkeeper/sketch sizes and W-TinyLFU-FW rounding/RNG
  are labelled implementation choices where references are silent; a
  different faithful parameterization could shift baseline performance and
  therefore `min_p theta_p`.
- Detector block evaluation (B=128) plus EWMA lag bounds detection speed;
  faster detection would need per-access evaluation at higher CPU cost.

## 14. Decisions still needed at approval

The design is ready for approval **as a design**; the following decisions are
Eyal's, must be recorded before freeze, and are not made by this document.
D1–D4 are the decisions the red-team correction surfaces; changing any of
them from the stated default changes the claim or the design and must be
written into the protocol before held-out generation.

- **D1 — A0 inclusion in `S_claim`.** Default: **included** (strongest
  claim; candidate must beat the exact-count Admission-LRU replica despite
  its unbounded metadata). Alternative: exclude A0, in which case the claim
  is renamed everywhere to superiority over the bounded-metadata members of
  `S_claim \ {A0}`, no statement about beating Admission-LRU/A0 is licensed,
  and A0 margins are reported descriptively only. Excluding A0 after seeing
  results is prohibited either way.
- **D2 — W-TinyLFU-AW scope.** Default: AW enters `S_claim` iff implemented
  and unit-tested before freeze; otherwise the claim excludes full
  W-TinyLFU and says so. Alternative: require AW and delay freeze until it
  passes unit tests, accepting the implementation cost for the broader
  claim. AW membership may never depend on its validation performance.
- **D3 — Superiority vs non-inferiority.** Default (this protocol):
  **superiority**, GP as defined — point margin >= +1.0pp over every member
  of `S_claim` with simultaneous lower bounds > 0. Alternative: a
  non-inferiority claim (e.g. candidate not worse than the strongest member
  by more than a stated margin, justified by overhead/simplicity) is a
  different, weaker hypothesis with different gates and power; adopting it
  requires rewriting Sections 1, 6, 8.1, and 11 and re-approval before
  freeze. It may not be adopted as a fallback after a GP FAIL/INCONCLUSIVE.
  Confirming superiority means accepting that FAIL/INCONCLUSIVE are likely
  if the true minimum margin is below ~1.25pp.
- **D4 — Config budget.** Default: base 32 configs x 12 seeds, family-balanced
  additions per Section 8.1 up to a cap of 64 configs, target predicted
  joint GP power >= 0.80 at `min_p theta_p = 1.25pp`. Decisions if the cap
  binds: raise the cap (more CPU simulation time; still local CPU, no GPU),
  accept the recorded lower predicted power and higher INCONCLUSIVE risk, or
  revisit D3 before freeze. The budget may not be "saved" by narrowing
  `S_claim`, pooling families, or dropping simultaneous bounds.
- **D5.** Accept gates GP/G3/G4/G5/G6 thresholds and the
  PASS/FAIL/INCONCLUSIVE rules (Section 11), including that GP PASS does not
  prove true margins >= +1.0pp.
- **D6.** Accept `c_trigger=5` primary with {0,25} sensitivity reported for
  the full contrast vector.
- **D7.** Accept held-out family (gradual migration + diurnal alternation)
  and its separate estimand.
- **D8.** Scale check cap=512 as secondary `min_p` reporting: in or out.
- **D9.** Compute: CPU-only local; no GPU needed and none will be claimed.

## 15. Deliverables and reporting requirements (when approved and run)

Frozen hashed protocol + registry (including `S_claim` membership, D1–D4
decisions, planning-simulation record, bootstrap seed), implementation +
unit tests, config/seed registry, raw per-trace CSV, aggregated JSON,
ablation tables, overhead measurements in native units, plots, and a
technical report with PASS/FAIL/INCONCLUSIVE verdict and Section 12 checklist
answered explicitly. Exploratory and confirmatory results kept separate
throughout.

Reporting rules specific to the corrected claim (violating any of these is a
reporting deviation, to be corrected before the result is cited):

1. **Full contrast table.** For every `p in S_claim`: `theta_hat_p`, `SE_p`,
   simultaneous `L_p`/`U_p`, the max-t critical value `q`, and identification
   of the binding member(s) attaining `min_p theta_hat_p` and `min_p L_p`.
   No table or summary may show only a validation-selected, weakest, or
   otherwise favourable comparator.
2. **Per-family table.** `theta_hat_{p,f}` for every `p` and family `f`,
   with `min_p` per family highlighted (G4), plus the G3 subgroup margins per
   `p` and held-out-family margins per `p` (G5).
3. **Claim sentence verbatim in scope.** The headline result uses the
   Section 3.1 wording with `S_claim` members named, states whether A0 and
   AW were in `S_claim`, and states that lower bounds are against 0, not
   +1.0pp. "Beats the best fixed policy" without the `S_claim` list is
   prohibited.
4. **Design record.** Final configs per family, Section 8.1 predicted joint
   GP power and whether the cap bound, `c_trigger` sensitivity vector at
   {0,5,25}, sensitivity intervals (Section 8.2) and any coverage warning.
5. **Verdict trace.** GP state with its arithmetic (`min_p theta_hat_p`,
   `min_p L_p`, any `U_p < +1.0pp` with member named), G3–G6 each with
   binding member/family, overall verdict by the Section 11 order.

---

## Appendix A. Change log vs RESEARCH_DESIGN.md

1. **Baseline fairness:** A1 best static margin (CMS) added to the best-fixed
   comparator; selection on validation only with stated tie-breaking; LRU/LFU/
   Aged and random/oracle admission explicitly excluded from the comparator
   with reasons. G7 threshold corrected from +0.5pp to +1.0pp and reclassified
   as a non-independent attribution check implied by G1, eliminating the
   contradictory-gate outcome. **Correction (focused revision):** an earlier
   revision wrongly claimed G1 implies G7 because A1 is in the selection
   set; that implication is false for a validation-selected comparator.
   G7 is now an independent gate with explicit FAIL/INCONCLUSIVE rules, and
   G1-pass + G7-fail is a coherent non-PASS outcome.
2. **Statistical power:** replaced independent-trace power claim (240 traces,
   0.47pp) with a config-clustering model (ICC, design effect, effective
   sample size, MDE table across rho). Design changed to 32 configs x 12
   seeds = 384 + 48 held-out family; more configs preferred over more seeds.
   Validation-driven, pre-freeze config-addition rule with a cap. Per-family
   precision limits stated; G4 reinterpreted accordingly.
3. **Inference:** cluster bootstrap by config (10,000 resamples, recorded
   seed) promoted to primary/gated interval; paired t demoted to sensitivity
   alongside Wilcoxon on config means and random-effects model; sign
   contradiction => INCONCLUSIVE.
4. **Cost accounting:** exact cost-adjusted hit-rate formula defined; trigger
   penalty separated from detector CPU and metadata, which are gated in
   native units and never converted to hit-equivalents. `c_trigger=5`
   justified as a sensitivity parameter, explicitly not a measured CPU
   conversion; A3 margin changes charged so AIMD is not exempt; pass-only-
   at-0 defined as FAIL.
5. **Metadata accounting:** contradictory combined bound replaced by separate
   cache-data vs incremental-metadata accounting with explicit per-component
   limits (sketch 1,024 B, ghost 512 B, detector <=192 B, controller <=64 B, RNG <=64 B, total
   <= 1,856 B at cap=128 as the exact sum of row caps, formula frozen). A0 exact-count unbounded metadata
   flagged as comparator-only asymmetry. CPU gate re-based from A0 to A1
   (same sketch, isolates detector cost).
6. **Baseline fidelity:** TinyLFU-LRU fully specified (CMS depth/width,
   4-bit counters, hash seeds, increment order, reset period, tie rule,
   fidelity checks). W-TinyLFU split into named W-TinyLFU-FW (required) and
   W-TinyLFU-AW (full adaptive window, comparator only if unit-tested before
   freeze); claiming full fidelity without AW prohibited; cyclic unit-test
   failure handling specified.
7. **Oracle interpretation:** A5 and oracle admission explicitly diagnostic-
   only, excluded from comparator/gates/selection; interface separation and
   code-audit check specified; detector-capture ratio defined as descriptive,
   conditional on positive denominator.
8. **Gates/verdicts:** G1–G7 table with rationale and coherence/achievability
   checks; PASS/FAIL/INCONCLUSIVE defined unambiguously with precedence,
   including conclusive-vs-inconclusive G1 failure and wide-CI safety.
9. **Reproducibility:** SHA-256 hashing of code tree, canonical config, seed
   lists, traces, environment; registry at freeze before held-out generation;
   one-time held-out procedure; post-result bug => exploratory downgrade and
   fresh held-out set for any confirmatory rerun; determinism check.
10. **Limitations/decisions:** expanded limitation list (clustering precision,
    penalty-parameter conditionality, AW omission, family-selection bias);
    approval decisions updated to match corrected design (sample size, AW
    scope, verdict rules).
11. **Red-team correction (2026-12-28), superseding items 1, 2, 3, and 8
    above where they conflict:** validation-selected single comparator and
    separate G7 replaced by frozen `S_claim` (A0, all five A1 margins,
    TinyLFU-LRU, W-TinyLFU-FW, AW iff ready before freeze) with `min_p`
    superiority gate GP; unweighted trace-mean estimand and unstratified
    cluster bootstrap replaced by family-balanced estimand (`w_f = 1/8`),
    stratified cluster bootstrap within families, and simultaneous max-t
    bounds; marginal power table demoted to an upper bound with a joint
    planning simulation for config additions. Full change log: Appendix D.

## Appendix B. Final recommendation (historical; superseded by Appendix D)

> Superseded 2026-12-28: the red-team review found two blockers in the design
> recommended below (PASS without beating the strongest fixed policy;
> inference inconsistent with the F1–F8 strata). This appendix is retained as
> history only. The current recommendation is Appendix D.

**READY FOR APPROVAL** — as a corrected design. The eight mandatory issues
are addressed: comparator includes A1 in its selection set with G7 as an independent gate; power accounts for
config clustering with a defensible 32x12 design and cluster bootstrap; cost
formula is exact with CPU/metadata in native units; metadata limits are
explicit and non-contradictory; TinyLFU/W-TinyLFU fidelity is specified with
honest FW/AW naming; oracles are diagnostic-only with interface separation;
gates are jointly coherent with unambiguous PASS/FAIL/INCONCLUSIVE;
reproducibility and one-time held-out evaluation are fully specified.

Focused revision applied: (1) G7 corrected to an independent gate without
the false G1-implies-G7 assumption; (2) the eight primary families F1-F8
enumerated exhaustively with 4 configs each, gate mapping, and Uniform
demoted to a non-gated control; (3) metadata budget closed as an exact,
measurable row-by-row sum with no unallocated remainder and unit-test
assertions (bound since corrected to <=1,776 B, Appendix C).

Not approved for execution by this document. Implementation begins only after
explicit approval of this protocol, including the Section 14 decisions. No
experiment was run, no previous artifact was modified, and no hypothesis is
claimed confirmed.


---

## Appendix C. Final scientific review (design only; historical)

> Superseded 2026-12-28 wherever it conflicts with the red-team correction
> (comparator/G7, estimand, bootstrap, power, gates, verdict): see
> Appendix D. Sections C.2–C.4 (detector/metadata, W-TinyLFU-FW fidelity,
> oracle interpretation) remain in force as incorporated in Sections 3–5
> and 7.

Independent methodology review of the four outstanding issues. Verified
facts, derivations, assumptions, and recommendations are labelled as such.
No simulation was run; the only computation is the closed-form power
arithmetic in Section 8.1. Previous results stand unchanged: Aged LFU FAIL
vs preregistered +3pp; Regime-Aware +1.47pp vs Admission-LRU, FAIL vs +2pp.

### C.1 Statistical power for G1 — derivation and correction

[Derivation] Section 8.1: P(pass G1+G2 | mu) =
1 - Phi((max(1.0, 1.96*SE) - mu)/SE). At 32x12, SE = 0.24/0.28/0.34pp for
rho = 0.2/0.3/0.5 (SD=2.6pp assumed from the previous lab), so the CI
condition is redundant and gate-pass is governed by mean >= 1.0. Hence 50%
at mu=1.0 at any n; 77–85% at mu=1.25; 92–98% at mu=1.47; mu required for
80%/90% gate-pass is 1.20–1.28pp / 1.30–1.43pp across the rho range.
[Assumption] SD=2.6pp and rho range are planning values; validation
estimates both for the G1 and G7 contrasts. [Recommendation, adopted]
Design effect mu_design=1.25pp, adaptation in blocks of 8 configs to
predicted 80% gate-pass, cap raised 56 -> 64 configs, achieved probability
recorded if the cap binds. The +1.0pp threshold is unchanged. Joint PASS
probability across all gates is lower than any marginal and unestimated —
stated as a limitation, not papered over.

### C.2 Detector and metadata — audit result

[Verified by construction] The Section 5 detector uses only EWMA/CUSUM
aggregates (78 B inventoried) and a 32-entry hash ghost ring (512 B); no
trailing window is stored. It fits the budget with headroom. [Correction]
The previous <=1,856 B table omitted sketch state (sample counter, hash
seeds) and over-allocated detector/controller/RNG; the closed budget is now
<=1,776 B at cap=128 with every row tied to a declared structure (Section 7).
A3's per-entry hit-flag bit is now explicitly charged (16 B) and can make
A3 ineligible if it breaks the total. Ghost collisions, lazy expiration,
counted-flag anti-double-counting, block-boundary trigger evaluation, and
hysteresis/cooldown are specified in Section 5.

### C.3 W-TinyLFU-FW fidelity — verified vs approximate

[Verified against reference descriptions and Caffeine behavior] Window LRU
~1%, main SLRU probation/protected with protected ~80% of main, probation
hit promotes, protected overflow demotes, probation LRU is the victim,
admission iff candidate estimate > victim estimate, randomized admission
only for a losing candidate with estimate >= 6 at probability 1/128
(hash-DoS mitigation — the earlier draft's "tie rule, probability increasing
in estimate" was wrong and is corrected), Caffeine-style sketch depth 4 /
4-bit / cap 15 / halving at sample 10*cap with the sample counter advancing
only on an actual increase. [Approximations, labelled] Window rounding
(1 entry at cap=128), recording every access vs Caffeine's lossy read
buffer, seeded counter-based RNG vs ThreadLocalRandom. [Correction]
TinyLFU-LRU is now the paper design (doorkeeper + conservative update +
estimate = min + doorkeeper bit, counter cap W/cap=10); the candidate/A1
sketch is named Caffeine-style, not "faithful TinyLFU." No full Caffeine
fidelity is claimed without W-TinyLFU-AW. Pseudocode and unit tests:
Section 3.3.

### C.4 Oracle interpretation — renamed

A5 is the **Oracle-Timed Diagnostic Reference**. [Derivation/reasoning]
Perfect timing with a fixed, unconditional relaxation action is not an
upper bound: some transitions should not trigger relaxation, and selective
online triggering can beat it. It establishes the effect of A2's action
under perfect timing only. It remains excluded from candidate selection,
comparator selection, and all gates; the capture ratio is descriptive and
may exceed 1 (Section 4).

### C.5 Additional consistency findings

1. G7's INCONCLUSIVE rule silently required CI lower bound >= +1.0pp;
   corrected to mirror G1+G2 (point >= +1.0, CI lower > 0). Section 11.
2. G4's wide-CI INCONCLUSIVE trigger would fire almost regardless of point
   estimates at 4 configs/family, making PASS near-unreachable; G4 is now
   explicitly a point-estimate rule with CIs reported. Section 11.
3. Percentile cluster bootstrap at ~32 clusters can undercover; CR2
   cluster-robust t added as the coverage sensitivity, and only CR2/primary
   sign contradiction is verdict-changing. Section 8.2.
4. Sketch update order and detector pre-record estimate are now pinned
   identically across policies (Sections 3.2, 5); all candidates have the
   same permitted information (past accesses + own state).
5. Trigger-cost, CPU, and metadata ledgers remain separate; c_trigger is a
   declared penalty parameter, never a CPU conversion (Section 6, unchanged).
6. Comparator selection (validation only, A1 in set, G7 independent),
   validation/held-out separation, freeze hashes, and one-time held-out
   evaluation were rechecked and stand as written (Sections 3.1, 10).

### C.6 Changes made in this review

Power section rewritten (gate-pass formula, table, design effect,
adaptation rule, cap 64); detector fully specified with state inventory;
metadata budget corrected to <=1,776 B with sketch-state row; TinyLFU-LRU
redefined as paper design and candidate sketch renamed Caffeine-style;
W-TinyLFU-FW pseudocode with corrected randomized-admission rule and unit
tests; A5 renamed with non-upper-bound interpretation; G7/G4 verdict rules
corrected for coherence; CR2 sensitivity added; limitations extended.
No threshold was lowered, no hypothesis added, no previous artifact touched.

### C.7 Unresolved decisions requiring Eyal's approval

Section 14 items 1–7, in particular: accept mu_design=1.25pp / 80%
gate-pass target / cap 64 configs (and 50% at mu=1.0); accept the corrected
<=1,776 B metadata bound; W-TinyLFU-AW scope (FW-only vs require AW before
freeze); held-out family choice; c_trigger=5; cap=512 scale check in/out.
This review is not execution authorization: no implementation directory, no
code, no traces, no tests, no experiment until explicit approval.

### C.8 Final verdict

**READY FOR APPROVAL**

---

## Appendix D. Red-team correction change log and verdict (2026-12-28)

Independent red-team verdict on the previous revision: **NOT READY**, two
blockers. This appendix records the correction; the corrected text is in the
body sections cited. No experiment was implemented or run, no threshold was
lowered, and no previous artifact was modified.

### D.1 Blocker 1 — PASS without beating the strongest fixed policy

*Defect.* The gated comparator was one policy selected on validation, with a
separate gate against the validation-selected A1 margin. Another fixed
policy (an unselected A1 margin, TinyLFU-LRU, W-TinyLFU-FW) could beat the
candidate on held-out traces while all gates passed, so the implied claim
"beats the strongest fixed policy" was untested.

*Correction.* Frozen claim set `S_claim` = {A0, A1(-2), A1(-1), A1(0),
A1(+1), A1(+2), TinyLFU-LRU, W-TinyLFU-FW} plus W-TinyLFU-AW iff implemented
and unit-tested before freeze (Section 3.1). No validation selection or
dropping of members; AW membership by readiness only; A0 exclusion only as a
pre-freeze decision that renames the claim (D1); no post-freeze membership
change. Hypotheses H4/H5 rewritten as per-member statements and absorbed
into the joint gate (Section 1). Performance gate GP (Section 11):

```
GP PASS          iff min_p theta_hat_p >= +1.0pp and min_p L_p > 0
GP FAIL          iff exists p in S_claim with U_p < +1.0pp
GP INCONCLUSIVE  otherwise
```

with `L_p`/`U_p` the simultaneous bounds of Section 8.2. G3, G4, and G5 are
likewise `min_p` rules (subgroup, per family, held-out family), so no gate
any longer references a selected comparator. Previous G1/G2/G7 are retired
into GP. Claim scope and reporting wording are pinned to the named
`S_claim` list, including the explicit caveat that GP PASS bounds true
margins away from 0, not above +1.0pp (Sections 3.1, 11, 15).

### D.2 Blocker 2 — Inference inconsistent with the F1–F8 strata

*Defect.* The estimand was an unweighted mean over held-out traces and the
cluster bootstrap resampled configs across families, so resamples changed
the family mix that the design fixes as strata; intervals targeted a
random-mixture quantity the protocol does not claim.

*Correction.* Estimand `theta_p = sum_f w_f theta_{p,f}` with `w_f = 1/8`,
estimator by config means within families then equal family weights
(Section 6). Inference by stratified cluster bootstrap: configs resampled
with replacement **within each family**, all seeds of a config together, the
same resample for candidate and every `p in S_claim` so cross-contrast
correlation is preserved; simultaneous max-t bounds
`theta_hat_p +/- q*SE_p` with `q` the 95th percentile of
`max_p |theta_hat_p^* - theta_hat_p|/SE_p` over 20,000 resamples, analytic
stratified `SE_p` (Section 8.2). Unadjusted per-contrast intervals (e.g.
1.96) are prohibited for gated bounds. Sensitivity analyses retargeted to
the same balanced estimand; they can downgrade PASS to INCONCLUSIVE on
material contradiction and can never upgrade a verdict. Small-strata
coarseness (4 configs/family at base, 8 at cap) is stated as a limitation,
not hidden by pooling.

### D.3 Consequential changes for consistency

- **Power (Section 8.1):** previous marginal table retained only as an upper
  bound; joint GP power is at most the smallest marginal and depends on the
  validation-estimated cross-contrast covariance. Design effect restated as
  `min_p theta_p = 1.25pp`; config additions by family-balanced blocks driven
  by a pre-freeze planning simulation (two scenarios, smaller governs), cap
  64 configs, achieved predicted power recorded if the cap binds. Noted that
  the shadow controller's +1.47pp vs Admission-LRU does not imply any
  `min_p` margin, so true joint power may be low and FAIL/INCONCLUSIVE are
  live outcomes.
- **Candidate selection (Section 2):** A2 vs A3 by validation
  family-balanced hit rate; secondary candidate descriptive only, no
  post-hoc correction rescue.
- **Oracle reporting (Section 4):** capture ratio against a selected
  comparator removed; A5 margins reported per member, descriptively.
- **Falsification (Section 12):** each failure mode names the blocking
  member/family, including static-margin, TinyLFU-family, A0, and
  family-specialist blockers.
- **Limitations (Section 13):** claim scope = named `S_claim`; GP PASS
  meaning; small strata; joint power; balanced weights as a design choice.
- **Freeze/reproducibility (Section 10):** `S_claim` membership, D1–D4
  decisions, planning-simulation record, and bootstrap seed hashed into the
  registry; changing membership, weights, thresholds, or inference after
  freeze is a new protocol version.
- **Reporting (Section 15):** full per-member table with simultaneous
  bounds and binding member, per-family `min_p` table, verbatim-scope claim
  sentence, design record, verdict trace.
- **Appendices B–C** marked historical/superseded where they conflict.

### D.4 Decisions still requiring Eyal's approval

Section 14, D1–D9. In particular: **D1** A0 inclusion (default included;
exclusion narrows and renames the claim); **D2** W-TinyLFU-AW scope (default
include iff ready before freeze, else claim excludes full W-TinyLFU, vs
require AW and delay freeze); **D3** superiority as defined vs a
non-inferiority claim (default superiority; NI is a different hypothesis
requiring rewrite and re-approval before freeze, never a post-result
fallback); **D4** config budget (default base 32, balanced additions to cap
64 for predicted joint GP power >= 0.80 at `min_p theta_p = 1.25pp`; if the
cap binds, raise it, accept lower predicted power, or revisit D3 — before
freeze). Until these are decided and the protocol is explicitly approved,
this remains **design only**: no implementation, no traces, no run, no GPU.

### D.5 Verdict

**READY FOR APPROVAL** — of the corrected design, subject to decisions
D1–D9 in Section 14. Reasoning: both red-team blockers are corrected by
construction (superiority is now tested against every member of a frozen
claim set with simultaneous bounds, so PASS without beating the strongest
held-out member is impossible; estimand, estimator, resampling, and bounds
all respect the fixed F1–F8 strata with `w_f = 1/8`), thresholds were not
lowered (GP/G3/G4/G5 scope widened from one selected comparator to `min_p`
over `S_claim`), and the remaining unknowns — true `min_p theta_p`, joint
power under the config cap, A0/AW scope, superiority vs non-inferiority —
are surfaced as explicit pre-freeze decisions rather than hidden in the
design. READY FOR APPROVAL is not approval to execute.
