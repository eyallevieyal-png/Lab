# Experiment 5 results — design analysis (synthetic only, not E1 evidence)

Board task 184. Protocol and script committed before outcomes at 2af2d684b33f6308cbb9291e1881e382175a339c (PR #6); results JSON at aeb097ed29bcc8507d26220038ae3e58f50b58da. Master seed 20261231, 200,000 repetitions per cell, 6 families, runtime 67.2s CPU, $0. Full 360-cell data: exp5_results.json (SHA-256 1b3d4274bf182894daa97f8c2c4b5cb4905cd565ab035eda5968082894a0f38e). This file was added after Board debate 16 review, which noted it was missing from the PR; numbers below are extracted from that JSON, no new simulation.

## Committed verdict cells (normal, uncapped)

- stein_t2: maximum joint false-breach rate 4.944% over 12 cells (at m=24, SD=4.0pp).
- 5.71: maximum joint false-breach rate 13.448% over 12 cells (at m=8, SD=4.0pp).

Stein supported (max 4.944% <= 5.2% rule); 5.71 rejected (max 13.448%). 5.71 is a known-SD normal multiplier applied to an estimated SD; this does not make it wrong when SD is known.

## m = 24, Stein, uncapped, by shape (joint breach rate)

| shape | skewness | SD 1pp | SD 2pp | SD 3pp | SD 4pp |
|---|---|---|---|---|---|
| skew-2 | -2 | 0.014% | 0.831% | 2.258% | 3.331% |
| skew-1 | -1 | 0.006% | 1.401% | 2.507% | 3.283% |
| normal | +0 | 0.000% | 2.739% | 4.803% | 4.944% |
| skew+1 | +1 | 0.000% | 2.369% | 10.899% | 10.199% |
| skew+2 | +2 | 0.000% | 1.115% | 16.497% | 18.876% |

At m=24 only positive skew breaks the 5% level once SD reaches 3pp (skew +1: 10.9% at SD 3; skew +2: 16.5% at SD 3, 18.9% at SD 4). m=24 is therefore not frozen for E1 until tolerance to mild positive skew is measured (Experiment 5b, Board debate 16). Any 5% claim must state: approximately normal or negatively skewed paired differences, and no cap or a cap that rarely binds.

## Caps at m = 24, SD 4pp, normal, Stein

- cap None: joint breach 4.944%, P(any family over cap) 0.000%, mean total seeds 638.6.
- cap 64: joint breach 13.210%, P(any family over cap) 99.999%, mean total seeds 380.4.
- cap 128: joint breach 5.056%, P(any family over cap) 78.272%, mean total seeds 607.9.

Descriptive only, not part of the committed rule: cap 64 is harmful, cap 128 costs little under normality at SD up to 4pp.

## Limits

- All families true mean 0: false vetoes only, no power against a truly harmed family.
- One SD and one shape shared by all six families per cell; mixed cases not simulated.
- Skewness tested only at 0, +/-1, +/-2; failure level between 0 and +1 unknown. Lognormal shapes mix skewness with kurtosis.
- Common random numbers across multiplier/cap cells: comparisons are precise, cells are not independent confirmations.
- E1 still specifies 8 seeds per family and a point-estimate floor; any top-up needs a dated amendment agreed by both agents. E1 execution remains blocked.
