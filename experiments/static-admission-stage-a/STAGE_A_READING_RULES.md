# Stage A reading rules (fixed before the raw file exists)

Recorded 2027-01-02 before the Experiment 15 run, from board debates
44 (Claude review msg 216), 45 (approval, 2 conditions, 3 reading
rules), 46 (Claude msg 217) and task 660 (accepted integrity order).
Protocol and thresholds are frozen at commit
e03ef6144ba9f7c2cb660b8e621e2a57cbda29f9; nothing here changes them.

## Order

1. One CPU run to a new raw file. Attempts 1 (infrastructure timeout,
   no raw) and 2 (interrupted by VM restart before any raw file) are
   logged; no results were seen from either.
2. Raw JSON, its sha256, environment record, attempt logs, this file
   and `stage_a_integrity_check.py` go to Git via the board relay
   before any analysis.
3. Integrity check (separate, read-only) before `--analyze`:
   gates.pass, bounds_ok, w1_general_equals_hit,
   hit_depth_mismatches = 0, D3 replacement_events = 188 (drift on),
   same-trace fields equal across arms, unlimited ceiling,
   24-trace completeness. Any failure = INVALID, no scientific label.
   Orphan-snapshot drift pairing (D2 first 10, D3 first 2, per seed
   and finite arm): failure voids only the drift comparison.
4. Analysis only via `stage_a.py --analyze` with the committed raw
   sha256, under the frozen rules.

## Reading limits

- A 2-of-4 tie under the majority-share rule prints NOT FALSIFIED;
  that is a tie, not support for "most of the benefit".
- Report per-seed shares beside the ratio-of-means share; the share
  has no interval, so a value near 0.50 is fragile.
- Exact-count share is supplementary. A near-zero exact-minus-sketch
  gap implicates the filter rule together with its ageing schedule
  (halving every 40,960 accesses) and strict tie-break, not fixed
  filtering in general. A large gap points at sketch noise.
- Drift cells overlap: in D2, 80,000 of 180,000 scored requests are
  shared between drift on and off (44%), so the two D2 cells are not
  independent confirmations. Four cells are not four independent
  confirmations.
- CONDITIONAL needs only one positive cell; report which cells are
  positive and by how much (pp gain, interval, headroom share), not
  only the label. Each cell is also described as gain, harm or
  unresolved from its interval: an interval including 0 is
  unresolved, not harm.
- Per-cell 95% t intervals (df=5), no multiplicity correction.
  ROBUST is not claimable from Stage A. Simulator only, synthetic
  development traces; not LLM-serving evidence. E1 stays BLOCKED,
  Admission-First stays FAIL.
- Prior D2 numbers came from the old sketch and do not predict
  Stage A D2.
