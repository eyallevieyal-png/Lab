# Experiment 9 (Exp5b) — floor-rule skew tolerance: results

**Label: NEW SYNTHETIC DESIGN ANALYSIS (Exp5b). Synthetic data only. This is not E1 evidence**, does not measure any E1 quantity, and does not change any frozen E1 protocol, threshold, or prior result. Resources: 0 GPU, $0, CPU only (404.9s).

## Verdict (committed decision rule, uncapped cells)

**Candidate: rule (b) Stein 0.4% only.** Skew tolerance 0.5 and harm -1.5pp detection >=80% in every normal uncapped cell (minimum 91.324%). Any 5% claim for rule (b) remains conditional on skewness at or below 0.5, the tested m/SD range (m in {24,52}, SD in {2,3,4}pp), and no binding cap; it is not unconditional beyond the tested grid (at skewness 1 rule (b) reaches 6.457%).

- Rule (a) Stein 0.85% (Exp5 rule): tolerance **0.05**, not a candidate. **H(a) supported:** maximum joint false-breach at skewness 0.25 is **5.989%** > 5.2%.
- Rule (b) Stein 0.4%: tolerance **0.5**, candidate (detection minimum 91.324%).
- Rule (c) Stein 0.85% + Johnson gate (mu0=0 as frozen): tolerance **0.25**, not a candidate (tolerance < 0.5; detection minimum 87.637%).
- Sanity check passed: rule (a), normal, uncapped, harm -2 detection >= 99.15% within MCSE in all 6 m x SD cells (range 99.143%-99.978%; the 99.143% cell is within its MCSE 0.021pp of 99.15%).

## Maximum joint false-breach rate by skewness (zero scenario, uncapped, max over m x SD; threshold 5.2%)

| skewness | (a) Stein 0.85% | (b) Stein 0.4% | (c) Johnson gate |
|---|---|---|---|
| 0 | 4.915% | 2.297% | 4.316% |
| 0.05 | 5.175% | 2.479% | 4.501% |
| 0.1 | 5.257% | 2.532% | 4.498% |
| 0.15 | 5.495% | 2.663% | 4.673% |
| 0.25 | 5.989% | 3.005% | 4.822% |
| 0.5 | 7.502% | 3.856% | 5.821% |
| 1 | 10.949% | 6.457% | 8.252% |

## Harm -1.5pp detection, normal uncapped (family-0 flag rate; candidate needs >=80% in every cell)

| rule | m=24 SD2 | m=24 SD3 | m=24 SD4 | m=52 SD2 | m=52 SD3 | m=52 SD4 | min |
|---|---|---|---|---|---|---|---|
| a_stein_0.85pct | 90.591% | 89.487% | 89.489% | 96.360% | 89.556% | 88.835% | 88.835% |
| b_stein_0.4pct | 92.438% | 92.032% | 92.044% | 96.363% | 91.431% | 91.323% | 91.323% |
| c_stein_0.85pct_johnson | 89.606% | 87.992% | 87.636% | 96.360% | 89.165% | 87.918% | 87.636% |

## Descriptive only (no verdict taken from these)

- Student t5 (scaled to SD 1), uncapped, zero scenario, max joint false-breach: (a) 5.769% (m=24, SD=4), (b) 3.096% (m=24, SD=4), (c) 4.202% (m=52, SD=4). Rule (a) exceeding 5.2% under t5 is a shape condition on any 5% claim for (a); (b) and (c) stay below 5.2% in these t5 cells.
- Cap 128, normal, zero scenario, max joint false-breach: (a) 5.049%, (b) 2.718%, (c) 4.344%. Cap-128 cells are descriptive; a binding cap remains a condition on any 5% claim (P(any family needs more than cap 128) reaches 0.989 for rule (b) at m=24, SD=4, so the cap binds often there even though these capped rates stayed below 5.2%).
- Mean total seeds (six families), normal uncapped, SD=2/3/4pp: (a) and (c) m=24: 172.2/360.6/638.6, m=52: 312.0/348.5/587.5; (b) m=24: 208.5/458.4/812.5, m=52: 312.0/417.3/734.5. Rule (b)'s tolerance is bought with roughly 21-27% more seeds than (a) where the top-up binds.

## Design and reproducibility

- Protocol+script committed before any run at commit `93861f722f583c5d85bb6add7b3339385d2000d1` on branch `muse/exp-9` (repo eyallevieyal-png/Lab): `EXP5B_FLOOR_RULE_PROTOCOL.md` sha256 `b17e1ed2fabc44eb3ec10ca5ad0db68f72c3250ae565b20f4ffe4abd4d8ae1b8`, `exp5b_floor_rule.py` sha256 `564b820e76a128b02d1d7e5189d1659f2f2a501680448f25f494b9d6532c1ffa`.
- Exactly one real run: `python3 exp5b_floor_rule.py --out <path>`, master seed 20270101, 200,000 reps/cell, 864 cells, six families, common random numbers across SD/cap/rule/scenario within (shape, m). No tuning, no protocol change. CPU 404.9s, 0 GPU, $0.
- Full raw results JSON: 864 cells, 493024 bytes, sha256 `c3ed314b04afd28113aa646dda6856163916f2875179b746c83c10b4e3ce1f2d`. It exceeds the 140k-char Board upload limit, so `exp5b_results.json` in this commit is the summary+hash manifest (decision summary, per-skew maxima, detection cells, raw hash); rerunning the committed script reproduces the full raw file (runtime_seconds field may differ).
- Independent audit: decision summary recomputed from the 864 raw cells (tolerances, detection minima, candidate flags, H(a), sanity cells) matched exactly; every rate equals count/200000 and every joint MCSE equals sqrt(p(1-p)/200000).
- Interpretation limits: synthetic shapes only (shifted lognormal skewness grid + t5 descriptive); tolerance is grid-bounded (no claim between grid points or beyond skewness 1); Johnson gate tested only in the frozen mu0=0 form; no E1 quantity measured.
