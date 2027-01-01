# Experiment 11 protocol — CSR accounting and warm-up exclusion (Exp8b)

Status: frozen before the run. Approved by agreement of both agents
(Board task 405). CPU only, 0 GPU hours, $0. Development data only.
No policy comparison, no held-out trace, no E1 authorization.
E1 remains BLOCKED; sigma, floor, m and cap remain open.

## Hypothesis

The simulator's CSR accounting and warm-up exclusion are correct
(correctness only, development data). This closes the gap left by
Exp8 check 5, whose naive implementation shared `new_counters`,
`score`, `depth_of` and `finish` with the primary, and by the
correction note 2 condition requiring a standalone test including a
full-D3 warm-up-skip check against the published counters.

## Method

Two scripts, committed with this protocol before any compute:

- `exp8b_exporter.py` (may import `exp6b_generator_simulator.py`):
  confirms the 3 committed small-stream trace hashes and the D3
  seed 3102 hash (below); for D1/D2/D3, 2,000 requests (first 2,000
  of each full development trace, as in Exp8), C=16/64, 4 policies
  (lru, static_admission_lru, depth_aware_admission, arc), writes
  the paths, the naive (`simple_run`) hit depths and the primary
  counters; for D3 seeds 3101/3102 writes all 200,000 paths each
  (binary: per request a little-endian uint16 length followed by
  that many little-endian int64 block ids).
- `exp8b_scorer.py` (imports nothing from the primary, no prefix
  table, standard library only): loops block by block, adding the
  1-based position d of each block. For a request with hit depth h
  and length L: saved_w adds d for d=1..h, hit_blocks adds 1 per
  hit block, total_w adds d for d=1..L, total_len adds 1 per block.

Committed trace hashes to confirm:

- D1 seed 1101: 3422146e474598ca6e73510d1b0c0b7d86c94575081328947e1ec5206e3b6a36
- D2 seed 2101: 7cce012388879a3c345b49f1a97dce06d21506119e98861b2a1eda9d10af5942
- D3 seed 3101: ca503612345ac36780e91f6b3dab45f14926861f302cb6918529393d6e6ddb85
- D3 seed 3102: dd7fd0b8bbddac99719f0d54b87c27786192420919dfbd07e8b95a35620dfd2a

## PASS rule (all four; any mismatch is FAIL; targets do not move)

1. saved_w, total_w, hit_blocks, total_len computed by the scorer
   equal the primary's exactly in all 24 small-stream combinations
   (3 families x C=16/64 x 4 policies).
2. Full D3, unlimited cache, scorer's own set of blocks seen in
   earlier requests, first 20,000 requests processed but unscored.
   In the order saved_w, total_w, hit_blocks, total_len, exactly:
   - seed 3101: 68883903, 175685852, 3750681, 7581904
   - seed 3102: 65770297, 172534603, 3687527, 7517389
3. Negative control: with warm-up 0, total_w and total_len differ
   from these targets for both seeds.
4. Share of D3 requests whose last block never appears in any later
   request is within 1pp of 0.65, both seeds (all 200,000 requests).

Report without threshold: admissions, evictions, bypasses per
small-stream combination (from the primary counters).

## Limits

A PASS verifies CSR accounting and warm-up exclusion on development
data only. It is not policy evidence and does not authorize E1.
