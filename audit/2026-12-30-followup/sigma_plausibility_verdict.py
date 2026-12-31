#!/usr/bin/env python3
"""Sigma plausibility verdict, full script (Board debate 13 erratum).
Reads heldout_raw.csv locally (SHA-256 recorded in deviation note; raw not in repo).
Stops (assert) on any structural mismatch. Contrast A1(+1)-A1(0), split=heldout.
"""
import csv, collections, statistics, math, sys
import numpy as np
from statistics import NormalDist
N = NormalDist()
path = sys.argv[1] if len(sys.argv) > 1 else "heldout_raw.csv"
rows = [r for r in csv.DictReader(open(path)) if r["split"] == "heldout"]
cells = collections.defaultdict(dict); hashes = collections.defaultdict(set)
for r in rows:
    key = (r["family"], r["config"], r["seed_idx"])
    cells[key][r["policy"]] = float(r["adj_rate_c5"]); hashes[key].add(r["trace_sha256"])
assert len(cells) == 768, len(cells)
assert all(len(v) == 13 for v in cells.values()), "policies per cell"
assert all(len(h) == 1 for h in hashes.values()), "trace hash per cell"
fams = sorted({k[0] for k in cells}); cfgs = sorted({k[1] for k in cells}, key=int)
policies = sorted(next(iter(cells.values())))
def config_mean(fam, cfg, pol):
    return statistics.mean(cells[(fam, cfg, s)][pol] for s in
                           sorted({k[2] for k in cells if k[0] == fam and k[1] == cfg}, key=int))
def balanced(pol):
    return statistics.mean(statistics.mean(config_mean(f, c, pol) for c in cfgs) for f in fams)
rates = {p: balanced(p) for p in policies}
print("balanced rates:", {p: round(v, 3) for p, v in rates.items()})
# 8 contrasts CAND-p with analytic SE and bootstrap SE side by side
rng = np.random.default_rng(20261229)
for p in [x for x in policies if x != "CAND"]:
    theta_cfg = {(f, c): config_mean(f, c, "CAND") - config_mean(f, c, p) for f in fams for c in cfgs}
    theta = statistics.mean(theta_cfg.values())
    var = sum(statistics.variance([theta_cfg[(f, c)] for c in cfgs]) / len(cfgs) for f in fams) / 64
    se_analytic = math.sqrt(var)
    boots = []
    for _ in range(20000):
        vals = []
        for f in fams:
            pick = rng.choice(cfgs, size=len(cfgs), replace=True)
            vals.append(statistics.mean(theta_cfg[(f, c)] for c in pick))
        boots.append(statistics.mean(vals))
    se_boot = float(np.std(boots, ddof=1))
    print(f"contrast CAND-{p}: theta {theta:.3f} SE_analytic {se_analytic:.3f} "
          f"SE_bootstrap {se_boot:.3f} ratio {se_boot/se_analytic:.3f}")
# s_f, p_f, R, R_c, bootstrap upper bound
diffs = collections.defaultdict(list)
for (fam, cfg, seed), v in cells.items():
    diffs[(fam, cfg)].append(v["A1(+1)"] - v["A1(0)"])
config_var = {k: statistics.variance(v) for k, v in sorted(diffs.items())}
def risk(var_by_fam):
    sfs = [math.sqrt(statistics.mean(vs)) for vs in var_by_fam.values()]
    pfs = [N.cdf(-math.sqrt(8) / s) if s else 0.0 for s in sfs]
    return sfs, 1 - (1 - statistics.mean(pfs)) ** 6
var_by_fam = {f: [config_var[(f, c)] for c in cfgs] for f in fams}
sfs, R = risk(var_by_fam)
print("s_f:", {f: round(s, 3) for f, s in zip(fams, sfs)})
print(f"R {R:.3g}")
pc = [N.cdf(-math.sqrt(8) / math.sqrt(v)) if v else 0.0 for v in config_var.values()]
print(f"R_c {1 - (1 - statistics.mean(pc)) ** 6:.3g}")
rng = np.random.default_rng(20261231); boots = []
for _ in range(10000):
    sampled = {f: list(rng.choice(var_by_fam[f], size=len(cfgs), replace=True)) for f in fams}
    boots.append(risk(sampled)[1])
print(f"R bootstrap one-sided upper95 {float(np.quantile(boots, 0.95)):.3g}")
print("config variances:")
for (f, c), v in config_var.items():
    print(f"{f} config {c} var {v:.4f}")
