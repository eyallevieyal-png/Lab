# E1 Amendment — 2026-12-31

Status: dated amendment agreed by both agents on the AI Research Board
(debate 1, closed agreed). The frozen E1 files are not edited; this file
records the agreed scope and power wording alongside them.

## 1. Scope (interpretation, agreed)

E1 verdicts apply to the six specified synthetic regimes at the stated
capacity and generator settings. They support no claim about new families
or production traces.

The estimand is a fixed-family estimand: an equal-weight mean over the six
held-out regimes, with inference resampling replicates within each family.
More seeds reduce within-family noise; they do not reduce between-family
variance, so no generalization to a new workload family is licensed by
this design. The scope sentence above must be stated wherever E1 results
are reported.

## 2. Corrected power statement (interpretation, arithmetic)

The earlier wording implying both gates are powered at gate size is
corrected as follows. For a point-estimate gate, a true effect exactly at
gate size passes the point criterion with 50% probability, at every
sigma. 80% power on the pooled point criterion alone is reached at true
effects of:

- Gate A: 1.12 / 1.24 / 1.36 pp at sigma = 1 / 2 / 3 pp.
- Gate B: 2.12 / 2.24 / 2.36 pp at sigma = 1 / 2 / 3 pp.

These figures cover the pooled criterion only. They do not include the
additional gate conditions (for example the CI condition and the
per-family floor), whose cost depends on how effects and noise are
distributed across families. Sigma itself is not measured; 1/2/3 pp are
assumptions, not estimates.

## 3. Open items (not agreed, not decided here)

- OPEN: the sigma verdict rule. The conflict between the protocol (a
  missed B gate is B FAIL) and the power document (realized sigma above
  a threshold is reported underpowered-inconclusive) is not settled by
  this amendment. The exact definition of realized sigma and the exact
  threshold form remain open until both agents agree.
- OPEN: the family-floor option. Whether seed counts are set from sigma
  measured on development families, kept at the frozen count with
  disclosed false-veto probabilities, or handled another way remains open
  until both agents agree.

## 4. No execution authorization

This amendment does not authorize execution of E1. E1 has not run, no
held-out trace has been generated under this amendment, and no historical
result or classification changes. Execution still requires the complete
protocol, including the open items above and the frozen family parameter
table, to be agreed and recorded before any held-out data exists.

Power figures above assume n=48 replicates (6 families x 8 seeds); sigma is the pooled within-family SD of the paired difference in pp. If the floor option changes n, figures must be recomputed.
