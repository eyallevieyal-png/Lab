# E1 seed checker v3 note - 2027-01-01

Label: infrastructure fix, no protocol change, no held-out data.
Supersedes e1_seed_checker_v2.py (merged a3698fec). Claude's merge-12
approval note flagged: an unknown family with an empty used list passed
v2 without error. Reproduced locally 2027-01-01: check(R, used with
unknown family X=[]) returned no errors under v2.

v3 (e1_seed_checker_v3.py, new file, relay add-only) errors on any used
family not in reserved, empty or not; all v2 rules unchanged. Test
output E1_SEED_CHECKER_TESTS_V3_2027-01-01.txt: 16/16 dummy cases as
expected (14 v2 cases + unknown-family empty + unknown-family seeds).

E1 remains BLOCKED; sigma, floor, m and cap remain open. The runner
must call check() and abort on any error (not yet implemented). No
held-out trace or real held-out list was generated.
