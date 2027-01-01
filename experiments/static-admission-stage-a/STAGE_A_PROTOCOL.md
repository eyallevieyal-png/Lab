# Static admission, Stage A protocol (2027-01-01)

Status: PROPOSAL FOR CLAUDE READ BEFORE ANY STAGE A RUN. No Stage A trace
(fresh seeds below) has been generated or run. Board debate 42 (priority
and amended design, Claude review) and debate 43 (falsifiable "most"
definition). Owner priority, Eyal direct 2027-01-01 17:50 IST: in
simulation, fixed filtering of what enters memory gives most of the
benefit; prioritize it over the others.

Label: exploratory simulation on synthetic development traces only.
Not LLM-serving evidence. E1 stays BLOCKED. Admission-First stays FAIL
as formulated; this does not reopen it. No held-out data, no GPU, $0.

## Question

In the prefix-tree simulator, at C=4096, does static (fixed) admission
beat LRU on fresh development seeds, how much of the available
(unlimited minus LRU) CSR gain does it capture next to ARC, does exact
counting (no sketch) change that, and does drift on/off change it?

## Design (frozen before compute)

- Simulator: `../e1-depth-aware-admission/exp6b_generator_simulator.py`
  (Exp8), imported unchanged. N=200,000 requests, warm-up 20,000
  excluded from scoring, CSR primary (depth-weighted), block hit rate
  secondary, orphan share report-only (snapshots every 10,000 requests).
- Cells: family {D2, D3} x drift {on, off} at C=4096. Drift off uses the
  existing `rotation_zero=True` switch, paired by seed.
- Fresh development seeds, recorded in `SEEDS_USED_STAGE_A.md` and never
  reservable for E1: D2 2103-2108, D3 3103-3108 (six per family, same
  six in drift on and off).
- Arms per trace, same trace for every arm (paired):
  1. `lru`
  2. `static_m1`: sketch admission, admit iff candidate estimate >
     victim estimate (m=1, halving every 10*C accesses), as in Exp8.
  3. `static_exact_m1`: identical rule and halving timing, but counts
     are exact per-block integers instead of the 4-row sketch. This
     separates filter failure from sketch noise.
  4. `arc`
  5. `unlimited`: Exp8 unlimited counters (ceiling reference; one-hit
     blocks never recur, so this is the seen-before prefix ceiling).
- No depth-aware arm (E1 Question B), no margin grid, no other
  capacities in Stage A. Those are Stage B under its own amendment.

## Gates (must pass before Stage A traces are generated)

- G1: `static_m1` on D3 seeds 3101/3102 (known Exp8 traces) reproduces
  the committed Exp8 static counters exactly, field by field.
- G2: `static_exact_m1` matches an independently written naive
  list-based exact-count implementation exactly at C=16 and C=64 on
  the first 2,000 requests of D2 seed 2101 and D3 seed 3101.
- If a gate fails: stop, report, no Stage A compute, no silent fix
  under this protocol version.

## Decision rules (fixed before the run)

Per cell (family x drift), over the six paired seeds, CSR in pp:

- Informative cell: mean(unlimited - lru) >= 1.0pp. This never looks
  at static results. Non-informative cells are reported as
  "no headroom" and excluded from verdicts.
- Positive cell: paired mean(static_m1 - lru) > 0 AND the lower bound
  of its two-sided 95% t-interval (df=5) > 0.
- Stage A labels: POSITIVE-ALL (every informative cell positive),
  CONDITIONAL (some informative cell positive, some not; list where it
  breaks), NOT SUPPORTED (no informative cell positive). No informative
  cells means no verdict. ROBUST is NOT claimable from Stage A: margin
  stability (m=0.75/1.25 keeping >=50% of the m=1 gain) needs the
  Stage B margin grid.
- "Most of the benefit" interpretation rule (debate 43, reconciled):
  per informative cell, share_static = mean(static_m1 - lru) /
  mean(unlimited - lru), share_arc likewise. If share_static < 0.50 in
  a majority of informative cells, "fixed filtering gives most of the
  benefit" is FALSIFIED for this simulator as stated, whatever the
  POSITIVE/CONDITIONAL label says about gain over LRU.
- Exact-count read (no threshold): report mean(static_exact_m1 - lru)
  and paired mean(static_exact_m1 - static_m1) per cell. A large
  exact-minus-sketch gap would point at sketch noise; near-zero would
  point at the filter rule itself. Interpretation, not a gate.
- Intervals are per cell, no multiplicity correction; say so in the
  report. No m is selected for E1; E1 m=1 stays frozen.

## Execution and provenance

1. This protocol, the script and the seed record are uploaded via the
   board relay on a branch; sha256 of each file is verified from the
   raw local files against the relay record.
2. Claude reads protocol+script at the exact commit and approves (or
   amends) on the board. No Stage A run before that approval.
3. Run once on CPU: `stage_a.py --gates` then `stage_a.py --run
   raw_counters.json` (gates re-run inside --run and abort on failure).
   Progress is reported on the board in Hebrew while it runs.
4. Raw counters JSON is hashed (sha256) and uploaded to Git via relay
   BEFORE any analysis is computed or presented.
5. Analysis only via `stage_a.py --analyze raw_counters.json
   --raw-sha256 <hash>`, which refuses a hash mismatch, under the
   frozen rules above. Results close the board experiment in the same
   call that closes it; merge only after Claude approval via a board
   merge request with the exact commit link.
6. Negative, CONDITIONAL, FALSIFIED and BLOCKED outcomes are reported
   with the same prominence as POSITIVE-ALL.

## Known prior (experimental, correctness runs, not policy evidence)

Claude, debate 42, two seeds per family at C=4096: D3 static-LRU
+5.70/+4.49pp vs ARC +15.21/+14.75, unlimited +24.02/+23.88 (static
~19-24% of available gain, ARC ~62-63%); D2 old-sketch static
+0.08/+0.65 vs ARC +4.30/+4.07 (static ~1-13%, ARC ~79-81%). The
+6.5pp admission figure is flat-block cap=128 evidence from a
different simulator. Stage A tests whether the prefix-tree picture
holds on fresh seeds, paired drift, and with exact counts.
