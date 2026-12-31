# Experiment 6 results — PASS (infrastructure only)

Protocol/table v2/code committed before the run at ddd0acc on branch
exp6-e1-generator-simulator (PR #7). Raw counters: exp6_results.json
in this directory. No policy comparison is interpreted here and no
policy-difference estimand was computed. No held-out trace was
generated. 0 GPU hours, $0, local CPU, numpy 1.26.4, Python 3.12.3.

## Analytic W/C (table v2, C=4096; H families arithmetic only)

| family | trunk | templates | branch groups | E[L] | W | W/C |
|---|---|---|---|---|---|---|
| H1 | 2 | 512 | 171 | 16.00 | 6830 | 1.667 |
| H2 | 3 | 384 | 77 | 24.00 | 7760 | 1.895 |
| H3 | 4 | 320 | 80 | 26.50 | 6963 | 1.700 |
| H4 | 5 | 256 | 32 | 32.00 | 6693 | 1.634 |
| H5 | 6 | 224 | 34 | 35.77 | 6485 | 1.583 |
| H6 | 8 | 192 | 16 | 43.92 | 6728 | 1.643 |
| D1 | 1 | 256 | 171 | 10.02 | 2226 | 0.544 |
| D2 | 10 | 192 | 12 | 51.95 | 7884 | 1.925 |

## D1 seed 1101 — PASS

- trace hash: `1e9da60644ce65ae808e6bf1d249a91eea5552d843d6a37c2f8af250acc70afd`
- requests 200000, warm-up 20000, C 4096, replacement events 0
- one-hit realised 0.0503 vs target 0.05; mean length realised 9.974 vs expected 9.990; length range [4, 21]
- runtime: generation 0.59s; policies (lru 3.7s, static_admission_lru 8.2s, depth_aware_admission 6.3s, arc 3.0s, belady_min_reference_plus_unlimited 11.6s); replay total 10.3s; trace total 43.8s
- checks: 1_replay_identical=PASS, 2_bounds_and_w1_exact=PASS, 3_unlimited_hit_depth=PASS, 4_length_bounds=PASS, 5_one_hit_within_1pp=PASS, 6_mean_len_within_0p5=PASS, 7_rotation0_unchanged=PASS, 8_namespaces_disjoint=PASS

| policy | CSR | block hit rate | admissions | bypasses | evictions | max cache |
|---|---|---|---|---|---|---|
| lru | 0.949657 | 0.954390 | 93092 | 0 | 88996 | 4096 |
| static_admission_lru | 0.949657 | 0.954390 | 7825 | 85267 | 3729 | 4096 |
| depth_aware_admission | 0.949657 | 0.954390 | 8125 | 84967 | 4029 | 4096 |
| arc | 0.949657 | 0.954390 | 93092 | 0 | 88996 | 4096 |
| belady_min_reference | 0.949657 | 0.954390 | 93092 | 0 | 88996 | 4096 |
| unlimited | 0.949657 | 0.954390 | 0 | 0 | 0 | 93092 |

## D1 seed 1102 — PASS

- trace hash: `1c1ecf8fab500c455131232c866ace3b963bd989665ba1ee1ab949d8a4ff0c31`
- requests 200000, warm-up 20000, C 4096, replacement events 0
- one-hit realised 0.0500 vs target 0.05; mean length realised 9.943 vs expected 9.943; length range [4, 22]
- runtime: generation 0.09s; policies (lru 0.5s, static_admission_lru 2.3s, depth_aware_admission 2.6s, arc 0.9s, belady_min_reference_plus_unlimited 4.4s); replay total 9.8s; trace total 20.8s
- checks: 1_replay_identical=PASS, 2_bounds_and_w1_exact=PASS, 3_unlimited_hit_depth=PASS, 4_length_bounds=PASS, 5_one_hit_within_1pp=PASS, 6_mean_len_within_0p5=PASS, 7_rotation0_unchanged=PASS, 8_namespaces_disjoint=PASS

| policy | CSR | block hit rate | admissions | bypasses | evictions | max cache |
|---|---|---|---|---|---|---|
| lru | 0.950724 | 0.954694 | 92348 | 0 | 88252 | 4096 |
| static_admission_lru | 0.950735 | 0.954703 | 7809 | 84522 | 3713 | 4096 |
| depth_aware_admission | 0.950735 | 0.954703 | 8862 | 83469 | 4766 | 4096 |
| arc | 0.950735 | 0.954703 | 92331 | 0 | 88235 | 4096 |
| belady_min_reference | 0.950735 | 0.954703 | 92331 | 0 | 88235 | 4096 |
| unlimited | 0.950735 | 0.954703 | 0 | 0 | 0 | 92331 |

## D2 seed 2101 — PASS

- trace hash: `3cf154b683a03c32bcd4a71a04660f831147b8dc91cfe339fbc0b80cd894aab7`
- requests 200000, warm-up 20000, C 4096, replacement events 96
- one-hit realised 0.7499 vs target 0.75; mean length realised 51.555 vs expected 51.567; length range [28, 64]
- runtime: generation 0.08s; policies (lru 4.7s, static_admission_lru 20.4s, depth_aware_admission 21.1s, arc 9.5s, belady_min_reference_plus_unlimited 24.2s); replay total 80.1s; trace total 160.2s
- checks: 1_replay_identical=PASS, 2_bounds_and_w1_exact=PASS, 3_unlimited_hit_depth=PASS, 4_length_bounds=PASS, 5_one_hit_within_1pp=PASS, 6_mean_len_within_0p5=PASS, 7_rotation0_unchanged=PASS, 8_namespaces_disjoint=PASS

| policy | CSR | block hit rate | admissions | bypasses | evictions | max cache |
|---|---|---|---|---|---|---|
| lru | 0.214561 | 0.345382 | 6748079 | 0 | 6743983 | 4096 |
| static_admission_lru | 0.215340 | 0.347989 | 19095 | 6587643 | 14999 | 4096 |
| depth_aware_admission | 0.210624 | 0.343212 | 31553 | 6566919 | 27457 | 4096 |
| arc | 0.257598 | 0.380759 | 6391062 | 0 | 6386966 | 4096 |
| belady_min_reference | 0.266065 | 0.387788 | 6314563 | 0 | 6310467 | 4096 |
| unlimited | 0.267890 | 0.389272 | 0 | 0 | 0 | 6300799 |

## D2 seed 2102 — PASS

- trace hash: `74db7d0d7c185159cbf0e336043ee4e5258164fd320a47a61d424a95ca4faa6d`
- requests 200000, warm-up 20000, C 4096, replacement events 96
- one-hit realised 0.7505 vs target 0.75; mean length realised 52.264 vs expected 52.274; length range [26, 64]
- runtime: generation 0.09s; policies (lru 4.6s, static_admission_lru 20.4s, depth_aware_admission 21.2s, arc 9.3s, belady_min_reference_plus_unlimited 24.1s); replay total 79.3s; trace total 159.1s
- checks: 1_replay_identical=PASS, 2_bounds_and_w1_exact=PASS, 3_unlimited_hit_depth=PASS, 4_length_bounds=PASS, 5_one_hit_within_1pp=PASS, 6_mean_len_within_0p5=PASS, 7_rotation0_unchanged=PASS, 8_namespaces_disjoint=PASS

| policy | CSR | block hit rate | admissions | bypasses | evictions | max cache |
|---|---|---|---|---|---|---|
| lru | 0.235192 | 0.354345 | 6749549 | 0 | 6745453 | 4096 |
| static_admission_lru | 0.241666 | 0.360438 | 21902 | 6547343 | 17806 | 4096 |
| depth_aware_admission | 0.228279 | 0.348291 | 25143 | 6612153 | 21047 | 4096 |
| arc | 0.275919 | 0.388303 | 6403526 | 0 | 6399430 | 4096 |
| belady_min_reference | 0.285058 | 0.395874 | 6319824 | 0 | 6315728 | 4096 |
| unlimited | 0.286750 | 0.397264 | 0 | 0 | 0 | 6306752 |

Overall: **PASS** — all eight checks held on all four traces, including identical replay trace hashes and counters, unlimited-capacity hit depth equal to longest previously seen prefix on every request, and rotation-zero template set unchanged.

Limitations: table v2 was authored in the protocol file (it did not exist in the repo at main bfa541d) from the proposed task-56 table plus operational parameters; this run validates the generator/simulator on development families only and licenses no held-out or policy claim. MIN/Belady is a non-optimal miss-count reference, not a CSR bound.
