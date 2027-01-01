# Experiment 8 (hypothesis 6b) — results: PASS (simulator correctness only)

Verdict: **PASS** — all 7 protocol checks held. Simulator-correctness only: no policy comparison interpreted, no policy-difference estimand, no CSR comparison computed, no held-out trace generated. A PASS supports only: the simulator implements slow drift, LogNormal lengths and the replacement sketch as specified, on development data. It does not support any policy-quality claim and does not authorize held-out E1 execution.

## Reproducibility

- Protocol: `EXP6B_PROTOCOL.md` sha256 `4ee6ea678016b368c0cd5eff514160ea2c11c7a2ce0535753d8be94b9c5ad148`
- Script: `exp6b_generator_simulator.py` sha256 `0334a9fd4ebf53d67cd55127e52aae2b3fdfc7e9417c180a15ba16c719c1da20`
- commit_sha (protocol+script, committed before run): `fc27d74bcf1d6d09d2629431bb83b8ffb77b71d7` on branch `muse/exp-8`, repo `eyallevieyal-png/Lab`
- Results commit: the commit adding this file and `exp8_results.json` on `muse/exp-8` (recorded on the Board at closure).
- Raw output: `exp8_results.json` sha256 `81fd7371c912cafcab4fbfdeca81a991ea2b1dc2e7a0efd8f59206fc72c45546`
- Command: `python3 exp6b_generator_simulator.py <out.json>` (exactly one real run, 2027-01-01, CPU only, 0 GPU, $0)
- Python 3.12.3, numpy 1.26.4; runtime total 673.7s
- Analytic D3: E[L]=41.715383, W=6620.800, C=4096, W/C=1.616406 (>1.5), branch groups=15

## Checks 1-7

### D3 seed 3101 — trace hash `ca503612345ac36780e91f6b3dab45f14926861f302cb6918529393d6e6ddb85`
- Check 1 (Exp6 checks 1-6): PASS {'exp6_1_replay_identical': True, 'exp6_2_bounds_and_w1': True, 'exp6_3_unlimited_hit_depth': True, 'exp6_4_length_bounds': True, 'exp6_5_one_hit_within_1pp': True, 'exp6_6_mean_len_within_0p5': True}; one-hit realised 0.649255 vs 0.65 (dev 0.0745pp <= 1pp); mean len 42.115785 vs expected 42.081115 (dev 0.0347 <= 0.5); len range [10,64]; unlimited hit-depth mismatches 0
- Check 2 (slow drift formula): PASS; formula_ok=True, no_repeat_slots=True, only_suffix_and_length_change=True, fresh_suffix_ids=True, branch_groups=15 (stay=True), replaced slots=188, length changed=176, all 19 epoch slot sets match formula
- Check 6 (one-hit last-block recurrence): PASS; 0/129851 = 0.0 <= 0.01
- Check 7 (w=1 general == hit blocks, exact): PASS for all 6 policies incl. unlimited
- Runtime trace total 459.0s (replay 130.5s)
- Per-policy counters (no interpretation): lru: csr=0.151905, block_hit_rate=0.300003, full_hits=17016, admissions=5890842, bypasses=0, evictions=5886746, bound_violations=0; static_admission_lru: csr=0.208889, block_hit_rate=0.347430, full_hits=24732, admissions=114461, bypasses=4984691, evictions=110365, bound_violations=0; depth_aware_admission: csr=0.121135, block_hit_rate=0.274822, full_hits=10112, admissions=67089, bypasses=5186045, evictions=62993, bound_violations=0; arc: csr=0.304009, block_hit_rate=0.421921, full_hits=45173, admissions=4860347, bypasses=0, evictions=4856251, bound_violations=0; belady_min_reference: csr=0.359794, block_hit_rate=0.468281, full_hits=56163, admissions=4481948, bypasses=0, evictions=4477852, bound_violations=0; unlimited: csr=0.392086, block_hit_rate=0.494689, full_hits=62926, admissions=0, bypasses=0, evictions=0, bound_violations=0
- Orphan share (report only): lru: mean=0.000232, final=0.000244, min=0.000000, max=0.000244; static_admission_lru: mean=0.231946, final=0.233398, min=0.188477, max=0.266357; depth_aware_admission: mean=0.267554, final=0.272949, min=0.248291, max=0.288818; arc: mean=0.000977, final=0.000732, min=0.000488, max=0.001709; belady_min_reference: mean=0.001770, final=0.030518, min=0.000244, max=0.030518

### D3 seed 3102 — trace hash `dd7fd0b8bbddac99719f0d54b87c27786192420919dfbd07e8b95a35620dfd2a`
- Check 1 (Exp6 checks 1-6): PASS {'exp6_1_replay_identical': True, 'exp6_2_bounds_and_w1': True, 'exp6_3_unlimited_hit_depth': True, 'exp6_4_length_bounds': True, 'exp6_5_one_hit_within_1pp': True, 'exp6_6_mean_len_within_0p5': True}; one-hit realised 0.649185 vs 0.65 (dev 0.0815pp <= 1pp); mean len 41.740505 vs expected 41.698609 (dev 0.0419 <= 0.5); len range [12,64]; unlimited hit-depth mismatches 0
- Check 2 (slow drift formula): PASS; formula_ok=True, no_repeat_slots=True, only_suffix_and_length_change=True, fresh_suffix_ids=True, branch_groups=15 (stay=True), replaced slots=188, length changed=182, all 19 epoch slot sets match formula
- Check 6 (one-hit last-block recurrence): PASS; 0/129837 = 0.0 <= 0.01
- Check 7 (w=1 general == hit blocks, exact): PASS for all 6 policies incl. unlimited
- Runtime trace total 153.8s (replay 75.1s)
- Per-policy counters (no interpretation): lru: csr=0.142449, block_hit_rate=0.297422, full_hits=17226, admissions=5865566, bypasses=0, evictions=5861470, bound_violations=0; static_admission_lru: csr=0.187348, block_hit_rate=0.338394, full_hits=24426, admissions=128548, bypasses=4985354, evictions=124452, bound_violations=0; depth_aware_admission: csr=0.110147, block_hit_rate=0.271179, full_hits=9989, admissions=68987, bypasses=5188560, evictions=64891, bound_violations=0; arc: csr=0.289972, block_hit_rate=0.416425, full_hits=45212, admissions=4864679, bypasses=0, evictions=4860583, bound_violations=0; belady_min_reference: csr=0.348179, block_hit_rate=0.463927, full_hits=56261, admissions=4481538, bypasses=0, evictions=4477442, bound_violations=0; unlimited: csr=0.381201, block_hit_rate=0.490533, full_hits=62965, admissions=0, bypasses=0, evictions=0, bound_violations=0
- Orphan share (report only): lru: mean=0.000232, final=0.000244, min=0.000000, max=0.000244; static_admission_lru: mean=0.244470, final=0.254150, min=0.208496, max=0.294189; depth_aware_admission: mean=0.271777, final=0.270752, min=0.255127, max=0.292969; arc: mean=0.001038, final=0.000732, min=0.000244, max=0.001709; belady_min_reference: mean=0.000293, final=0.000732, min=0.000244, max=0.000732

- Check 3 (sketch row independence, 65,536 real IDs): PASS; composition {'pool_size': 4263275, 'recurring_pool': 12422, 'onehit_pool': 4250853, 'selected': 65536, 'distinct_selected': 65536, 'selected_recurring': 191, 'selected_onehit': 65345, 'selected_onehit_unique_above_2pow24': 12096}; 12 ordered pairs, ratio to 1/4096 in [0.9456, 1.1567] (allowed [0.5, 2.0]); pairs_both range [121, 148]
- Check 4 (sketch never underestimates, halving off): PASS; D1_seed1101: distinct=3143, violations=0, min(est-exact)=0; D2_seed2101: distinct=65962, violations=0, min(est-exact)=3; D3_seed3101: distinct=48297, violations=0, min(est-exact)=0
- Check 5 (primary == naive implementation): PASS; 24 combinations (3 streams x C=16/64 x 4 policies), all hit-depth mismatches 0 and counters exactly equal
- Small-stream trace hashes: {'D1_seed1101': '3422146e474598ca6e73510d1b0c0b7d86c94575081328947e1ec5206e3b6a36', 'D2_seed2101': '7cce012388879a3c345b49f1a97dce06d21506119e98861b2a1eda9d10af5942', 'D3_seed3101': 'ca503612345ac36780e91f6b3dab45f14926861f302cb6918529393d6e6ddb85'}

## Report only (no threshold)

- D2 seed 2101 old-vs-new sketch shadow: decisions=6482552, new admit=51118, new bypass=6431434, old would-admit=3794010, old would-bypass=2688542, differ=3787846 (share 0.584314); new-admit/old-bypass=22477, new-bypass/old-admit=3765369. No CSR reported for this run.

Audit: headline numbers recomputed independently from `exp8_results.json` (W/C, one-hit/mean-len deviations, per-policy CSR= saved_w/total_w, block hit rate, w1 equality, bounds, check-3 ratios, shadow sums/share) — all match.
