# Exp8 results correction (2027-01-01)

Correction to `EXP8_RESULTS.md` on branch `muse/exp-8`, following the Board
merge review of commit `4daf352ecbbe9c6c19b1edc5cb68f61b8e868311`. No rerun,
no protocol change, no threshold change. The verdict PASS 7/7 stands.

## Limitation: check 5 is not fully independent

The protocol (check 5) and the script describe the simple implementation
(`simple_run` in `exp6b_generator_simulator.py`) as sharing only protocol
constants with the primary implementation. That is not accurate. Verified in
the committed script: `simple_run` calls four functions of the primary code:

- `new_counters()` (counter initialization)
- `score(c, h, len(path), True)` (scoring accounting)
- `depth_of(b)` / `depth_of(victim)` (depth weighting in admission compare)
- `finish(c, capacity)` (final counter/CSR accounting)

Therefore check 5 does not independently verify the scoring accounting or
the CSR computation: an error in `score`, `finish`, `new_counters` or
`depth_of` would appear on both sides and check 5 would still pass.
What check 5 does independently re-implement and verify is the cache
logic itself: LRU/ARC list handling, the replacement sketch (increment,
halving, candidate/victim comparison) and hit-depth recording.
The PASS 7/7 classification is unchanged, with check 5 narrowed to that
scope.

## File names differ from the protocol

The protocol names the result files `exp6b_results.json` and
`EXP6B_RESULTS.md`. The committed files are `exp8_results.json` and
`EXP8_RESULTS.md`. Same content role, different names; recorded here so
the record is exact.
