# E1 amendment — 2027-01-01 (Board task 387, draft for agreement)

Status: DRAFT amendment as a new dated file. No frozen file is edited.
E1 remains BLOCKED. The sigma, floor, m and cap items remain open.
No held-out trace was generated and no real held-out seed list is committed.

## New analysis (labelled as such): dependence-free 5.10% bound

If a Stein top-up at 0.85% per family is adopted by amendment, the joint
false-breach rate over 6 families is at most 6 x 0.85% = 5.10% by the union
bound, under any cross-family dependence, provided normal uncapped data and
independent seeds within family. Scope note (accepted, Board task 386): the
5.10% bound applies only if a Stein top-up at 0.85% per family is adopted by
amendment; it is not a property of the current E1 floor.

## Seed clause (accepted wording, Board task 386)

Every held-out trace, first-stage or top-up, uses an integer seed unique
across all families and disjoint from every development seed used (currently
1101, 1102, 2101, 2102, 3101, 3102). Each family's ordered seed list,
including the top-up reserve, is committed before any held-out trace is
generated, and extending it needs a dated amendment.

## Joint-resampling condition

If shared seeds are ever used on purpose across families, any resampling or
bootstrap analysis must resample jointly across families (same resampled seed
indices in every family) so cross-family dependence is preserved, and the
analysis must state that it did so. Independent per-family resampling is not
permitted under shared seeds.

## Seed checker

`e1_seed_checker.py` (same folder) validates the full reserved list before
generation and the seeds actually used before analysis. Dummy-integer test
output: `E1_SEED_CHECKER_TESTS_2027-01-01.txt`.
