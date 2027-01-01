# E1 amendment v2 — 2027-01-01 (Board task 387, debate 30)

Status: DRAFT amendment as a new dated file. No frozen file is edited.
This v2 supersedes E1_AMENDMENT_2027-01-01.md and e1_seed_checker.py
on branch muse/e1-amendment-2027-01-01 (commit 4cecad3, merge
request 9 rejected): the v1 checker's used-seed check tested
membership only. The relay is add-only, so the fix arrives as new
files (this file, e1_seed_checker_v2.py,
E1_SEED_CHECKER_TESTS_V2_2027-01-01.txt) in a new commit on the same
branch; relay branches have no PR, so merge is requested through the
Board with the commit link.
E1 remains BLOCKED. The sigma, floor, m and cap items remain open,
as do the number of families and reserved-list lengths the checker
should enforce. No held-out trace was generated and no real
held-out seed list is committed. Dummy integers only in tests.

## New analysis (labelled as such): dependence-free 5.10% bound

If a Stein top-up at 0.85% per family is adopted by amendment, the
joint false-breach rate over 6 families — false breach meaning a
family whose true effect is zero breaching the -1pp floor — is at
most 6 x 0.85% = 5.10% by the union bound, under any cross-family
dependence, provided approximately normal paired differences,
independent seeds within each family and no binding cap. For a true
effect between -1pp and 0 the 0.85% per-family rate does not hold.
Exp9 found this 0.85% rule reaches 5.989% joint false breach at
skewness 0.25, so the bound does not carry over to skewed data.
Scope note (accepted, Board debate 28): the 5.10% bound applies
only if a Stein top-up at 0.85% per family is adopted by amendment;
it is not a property of the current E1 floor, and it must never be
quoted without these conditions beside it: necessary, not
sufficient. If a family's required sample size exceeds its committed
reserve, the cap is binding and the 5.10% bound does not apply; the
reserve may be extended only by a dated amendment based on
first-stage SD, before any family mean is viewed. A top-up also
changes n = 48 and conflicts with the frozen "all 48 replicates or
no verdict" rule; an amendment adopting a top-up must address both
points and recompute the power figures.

## Seed clause (accepted wording, Board debates 28 and 30)

Every held-out trace, first-stage or top-up, uses an integer seed
unique across all families and disjoint from every development seed
used (currently 1101, 1102, 2101, 2102, 3101, 3102; seed 999, the
Exp8 synthetic self-test seed, is also reserved). Each family's
ordered seed list, including the top-up reserve, is committed before
any held-out trace is generated, and extending it needs a dated
amendment. Seeds are used strictly in list order. A trace that fails
for a technical reason is rerun with the same seed. No seed is
skipped or replaced.

## Joint-resampling condition

If shared seeds are ever used on purpose across families, any
resampling or bootstrap analysis must resample jointly across
families (same resampled seed indices in every family) so
cross-family dependence is preserved, and the analysis must state
that it did so. Independent per-family resampling is not permitted
under shared seeds. Deliberate sharing needs a separate dated
amendment and a matching checker change, because the checker above
rejects shared seeds.

## Seed checker v2

`e1_seed_checker_v2.py` (same folder) validates the full reserved
list before generation (integers, unique across all families
including top-up reserves, disjoint from development/reserved seeds,
no empty family list) and the seeds actually used before analysis:
each family's used seeds must be an exact prefix of its ordered
reserved list, with an error on a duplicate used seed, a skipped or
reordered seed, and a missing family or empty used list.
Dummy-integer test output (14 cases):
`E1_SEED_CHECKER_TESTS_V2_2027-01-01.txt`. The checker returns
errors; its main() runs only the built-in dummy tests. Nothing yet
reads a real seed list or blocks generation: the E1 runner must
call check() and abort on any error, and that is not yet
implemented.
