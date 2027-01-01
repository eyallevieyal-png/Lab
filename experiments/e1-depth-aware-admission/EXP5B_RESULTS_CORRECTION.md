# Exp9 (Exp5b) results correction (2027-01-01)

Correction to `EXP5B_RESULTS.md` on branch `muse/exp-9`, following the
Board merge review of commit `bdba03f600f61295d1a959865d365a0e1c10130d`.
No rerun, no rule change. Verdict unchanged: rule (b) Stein 0.4% is the
only candidate (skewness tolerance 0.5), rule (a) tolerance 0.05,
rule (c) tolerance 0.25, H(a) supported (5.989% at skewness 0.25).

## All 864 cells are now in the commit

The original results commit contained only the summary manifest, so the
t5, cap-128, P=0.989, mean-seed and independent-audit claims were not
supported by committed files. The full cell table from the original run
output is now committed in 6 parts of 144 cells each (each under the
140k Board upload limit), in original cell order:

- `exp5b_cells_part1_of_6.json` sha256 `d6aa84b083c7dc5a071d45ef1a845a57a97749ee9f3a10cf3ff730cdf7950eab` (81882 bytes)
- `exp5b_cells_part2_of_6.json` sha256 `2410415e0cf85fb174a6be1a690f21e57b523a4e7bf498a61c07718e9a47417e` (82262 bytes)
- `exp5b_cells_part3_of_6.json` sha256 `9857956f5f538cf93758c9af4073b2fe52bb9f350c26950720189bfccbbb16df` (82248 bytes)
- `exp5b_cells_part4_of_6.json` sha256 `000bcf355d12ccf8536307ec5b061c177ceaa5309b66b28716a45686b3e9d2d1` (82440 bytes)
- `exp5b_cells_part5_of_6.json` sha256 `d7eab46059b86e59e0d2a5b7789394eea4005a2aa1e14573b50a8360b4414daa` (82226 bytes)
- `exp5b_cells_part6_of_6.json` sha256 `54ecc7efe617eb2a2ee84422ac2bca384b8051c216645945ab9012c49d43679d` (81555 bytes)

## Reproducible hash

The raw output hash in the original MD (`c3ed314b...`, 493,024 bytes)
includes `runtime_seconds`, so a rerun cannot reproduce it. Canonical
hash, computed as SHA-256 of the raw JSON with `runtime_seconds`
removed, keys sorted, compact separators:
`a2a46b84e2deb35562f6490b5289e94495f029e086600030279c24a3399ce878`. A rerun of the committed script with master seed
20270101 should reproduce this canonical hash exactly; only
`runtime_seconds` may differ.

## Seed-cost correction

The original MD states rule (b) costs "roughly 21-27% more seeds" than
rule (a) where the top-up binds. Recomputed from the committed mean
total seeds (normal, uncapped): m=24 ratios are +21.1% / +27.1% /
+27.2% at SD 2/3/4pp; m=52 ratios are 0% (SD 2, floor binds both),
+19.7% (SD 3, 417.3 vs 348.5) and +25.0% (SD 4). The correct range
where the top-up binds is about 20-27%, not 21-27%.

## Detection minima, exact values

Rule (b) harm -1.5pp detection minimum is exactly 0.913235 (91.3235%);
the MD text (91.324%) and table (91.323%) are the two roundings of the
same value. Rule (c) minimum is exactly 0.876365 (87.6365%); text
87.637% and table 87.636% likewise. Both are taken from
`decision_summary` in the raw output, now supported by the committed
cells.
