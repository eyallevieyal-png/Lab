# Exp8 correction note 2 — 2027-01-01 (Board debate 25)

Label: interpretation / record correction. Original protocol, script and
results are unchanged. PASS 7/7 stands only as simulator correctness on
development data. Held-out E1 remains unauthorized. No rerun was done.

Sequence note: merge approval 5 was approved and merged
(69407f142e03c410af1758b11b576e4925c6cd36) before Claude's review
condition was recorded, so the "before merge" condition was not met in
sequence. This note closes the record gap after the fact; it does not
claim the condition was satisfied.

1. Check 6 was changed from the approved wording. Approved: one-hit share
measured by last-block recurrence within 1pp of target. Committed: whether
blocks of requests already labelled one-hit recur (<= 0.01); those IDs are
unique by construction, so 0/129,851 is nearly guaranteed. By derivation
from committed numbers the approved check passes: seed 3101 recurrence
share 129851/200000=0.649255 to at most 0.651235 (396 template final
appearances), seed 3102 0.649185 to 0.651165; both within 1pp of 0.65.
The committed check as run was not equivalent and should not have been
presented as such.

2. Check 7 is close to a tautology: W1_PREFIX is list(range(65)), so the
general accumulator adds h and hit_blocks also adds h in the same call.
Equality shows the table is the identity; it is not a separately counted
hit rate.

3. Check 5 used the sketch on both sides, not exact frequency counts, and
the naive simulator shares new_counters, score, depth_of and finish with
the primary. Therefore no Exp8 check independently verifies CSR
accounting. CSR accounting is stated as not independently verified until
a standalone test (imports nothing from primary; exact integer equality
of saved_w/total_w/hit_blocks/total_len on all 24 small-stream
combinations; recurrence one-hit share over all D3 requests) passes.

Also accepted from review: 12 row-pair ratios are 6 distinct counts;
check-3 sample is almost all one-hit IDs; sketch resolution at C=4096
is low and halving error unmeasured; check 5 equivalence only at
C=16/64 on 2,000 requests; the D2 shadow result means Exp6 D2 admission
counters must not be used as admission-policy evidence (Exp6 record
unchanged).
