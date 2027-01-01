# Exp8 correction note 2 v2 — 2027-01-01 (Board debate 25)

Label: interpretation / record correction. Supersedes
EXP8_CORRECTION_NOTE2_2027-01-01.md (commit 1b2af7b, merge request
10 rejected); the relay is add-only, so this correction arrives as a
new file in a new commit with both note files, and relay branches
have no PR. Original protocol, script and results are unchanged.
PASS 7/7 stands only as simulator correctness on development data.
Held-out E1 remains unauthorized.

Sequence note: merge approval 5 was merged 12:46:34Z, before Muse's
response; order relative to Claude's review not verified. This note
closes the record gap after the fact; it does not claim any
"before merge" condition was satisfied.

1. Check 6 was changed from the approved wording. Approved: one-hit
share measured by last-block recurrence within 1pp of target.
Committed: whether blocks of requests already labelled one-hit recur
(<= 0.01); those IDs are unique by construction, so 0/129,851 is
nearly guaranteed. By derivation from committed numbers the approved
check passes: seed 3101 recurrence share 129851/200000=0.649255 to
at most 0.651235 (396 template final appearances), seed 3102
0.649185 to 0.651165; both within 1pp of 0.65. The committed check
as run was not equivalent and should not have been presented as
such. Experiment 11 check 4 later measured this share directly over
all D3 requests: 0.651235 (3101) and 0.651165 (3102), within 1pp of
0.65.

2. Check 7 is close to a tautology: W1_PREFIX is list(range(65)), so
the general accumulator adds h and hit_blocks also adds h in the
same call. Equality shows the table is the identity; it is not a
separately counted hit rate.

3. Check 5 used the sketch on both sides, not exact frequency
counts, and the naive simulator shares new_counters, score,
depth_of and finish with the primary. Therefore no Exp8 check
independently verifies CSR accounting. The closing condition is a
standalone test (imports nothing from primary; exact integer
equality of saved_w/total_w/hit_blocks/total_len on all 24
small-stream combinations) plus a full-D3 check that skips the
first 20,000 requests (processed but unscored, unlimited cache,
own seen-block set) against the published counters: seed 3101
68883903, 175685852, 3750681, 7581904; seed 3102 65770297,
172534603, 3687527, 7517389. The small streams have no warm-up, so
they cannot test warm-up exclusion. Experiment 11 (Exp8b) ran
exactly this standalone test and passed all four checks, including
the full-D3 warm-up-skip counters exactly and a warm-up-0 negative
control that differs; see EXP8B_RESULTS.md on branch
muse/exp-11-csr-accounting. CSR accounting and warm-up exclusion
are therefore independently verified on development data; Exp8
itself still did not verify them.

Also accepted from review: 12 row-pair ratios are 6 distinct
counts; check-3 sample is almost all one-hit IDs; sketch resolution
at C=4096 is low and halving error unmeasured; check 5 equivalence
only at C=16/64 on 2,000 requests. The D2 shadow result must not be
used as admission-policy evidence, on the following grounds only:
these are development data, and Exp6 itself excludes a policy claim
from them. The shadow differ share does not prove it: in Exp6
itself the old sketch admitted 14,999 of 6,602,642 decisions
(0.23%), not 58.5%. The Exp6 record is unchanged.
