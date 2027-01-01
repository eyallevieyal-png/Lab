# Experiment 11 results — CSR accounting and warm-up exclusion (Exp8b)

Verdict: PASS (all four protocol checks). CPU only, 0 GPU, $0,
development data only. No policy comparison, no held-out trace.
Protocol and both scripts were uploaded via the Board relay and
pushed as 8011eb23fff578c2e7181359cc384f605bf0ff40 on branch
muse/exp-11-csr-accounting before compute; raw sha256 verified for
all three files. The scorer imports nothing from the primary and
uses no prefix table. E1 remains BLOCKED.

Trace hashes confirmed: D1 1101, D2 2101, D3 3101 and D3 3102 all
match the committed hashes in the protocol.

## Check 1 — 24 small-stream combinations (exact equality)

saved_w/total_w/hit_blocks/total_len equal the primary exactly in
24/24 combinations. Admissions/evictions/bypasses reported without
threshold. Primary vs naive hit-depth mismatches: 0 in all 24.

| family | C | policy | saved_w | total_w | hit_blocks | total_len | admissions | evictions | bypasses |
|---|---|---|---|---|---|---|---|---|---|
| D1 | 16 | lru | 2660 | 119663 | 2095 | 20139 | 18012 | 17996 | 0 |
| D1 | 16 | static_admission_lru | 2101 | 119663 | 2044 | 20139 | 1653 | 1637 | 16312 |
| D1 | 16 | depth_aware_admission | 1999 | 119663 | 1999 | 20139 | 535 | 519 | 17515 |
| D1 | 16 | arc | 2545 | 119663 | 2149 | 20139 | 17908 | 17892 | 0 |
| D1 | 64 | lru | 5585 | 119663 | 2584 | 20139 | 17515 | 17451 | 0 |
| D1 | 64 | static_admission_lru | 2517 | 119663 | 2211 | 20139 | 1484 | 1420 | 16023 |
| D1 | 64 | depth_aware_admission | 2174 | 119663 | 2036 | 20139 | 636 | 572 | 16936 |
| D1 | 64 | arc | 6911 | 119663 | 2931 | 20139 | 17129 | 17065 | 0 |
| D2 | 16 | lru | 0 | 2767994 | 0 | 103651 | 103651 | 103635 | 0 |
| D2 | 16 | static_admission_lru | 80694 | 2767994 | 14824 | 103651 | 2621 | 2605 | 81622 |
| D2 | 16 | depth_aware_admission | 0 | 2767994 | 0 | 103651 | 2548 | 2532 | 100643 |
| D2 | 16 | arc | 0 | 2767994 | 0 | 103651 | 103651 | 103635 | 0 |
| D2 | 64 | lru | 154046 | 2767994 | 21460 | 103651 | 81939 | 81875 | 0 |
| D2 | 64 | static_admission_lru | 112617 | 2767994 | 20232 | 103651 | 582 | 518 | 79493 |
| D2 | 64 | depth_aware_admission | 109945 | 2767994 | 19990 | 103651 | 856 | 792 | 79636 |
| D2 | 64 | arc | 334526 | 2767994 | 27496 | 103651 | 74794 | 74730 | 0 |
| D3 | 16 | lru | 135 | 1973754 | 27 | 84660 | 84338 | 84322 | 0 |
| D3 | 16 | static_admission_lru | 87812 | 1973754 | 17567 | 84660 | 1830 | 1814 | 64903 |
| D3 | 16 | depth_aware_admission | 0 | 1973754 | 0 | 84660 | 1544 | 1528 | 83035 |
| D3 | 16 | arc | 82575 | 1973754 | 16515 | 84660 | 68145 | 68129 | 0 |
| D3 | 64 | lru | 90921 | 1973754 | 18054 | 84660 | 66573 | 66509 | 0 |
| D3 | 64 | static_admission_lru | 90906 | 1973754 | 18086 | 84660 | 1710 | 1646 | 64774 |
| D3 | 64 | depth_aware_admission | 89955 | 1973754 | 17991 | 84660 | 1226 | 1162 | 65270 |
| D3 | 64 | arc | 93625 | 1973754 | 18337 | 84660 | 66323 | 66259 | 0 |

## Checks 2-4 — full D3, unlimited cache, 20,000 warm-up unscored

- Seed 3101: saved_w 68883903, total_w 175685852, hit_blocks 3750681, total_len 7581904 — exact match to target. Warm-up 0 negative control: total_w 195124626, total_len 8423157 (both differ). Last block never appears later: 130247/200000 = 0.651235, within 1pp of 0.65. Paths file sha256 be90eabb7aa51b59252a671b17fb622e8def6897978f7031a3668aa8345b68dc.
- Seed 3102: saved_w 65770297, total_w 172534603, hit_blocks 3687527, total_len 7517389 — exact match to target. Warm-up 0 negative control: total_w 191499142, total_len 8348101 (both differ). Last block never appears later: 130233/200000 = 0.651165, within 1pp of 0.65. Paths file sha256 5ab3eb8f3c5160db88b8c9d5131d2e90954d8b7b738f1578c0009039f36847ba.

A PASS verifies CSR accounting and warm-up exclusion on
development data only. It is not policy evidence and does not
authorize E1; sigma, floor, m and cap remain open.
