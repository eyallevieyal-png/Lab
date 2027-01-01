#!/usr/bin/env python3
"""Experiment 9 (Exp5b): floor-rule skew tolerance design analysis.

NEW SYNTHETIC DESIGN ANALYSIS, synthetic data only, not E1 evidence.
Protocol: EXP5B_FLOOR_RULE_PROTOCOL.md (committed before any run).
0 GPU, $0, CPU only.

--dry-run prints the design grid and deterministic constants only.
--smoke runs deterministic unit checks on hand-computed examples only.
Neither draws random numbers nor computes any rate.
"""
import argparse
import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import stats

MASTER_SEED = 20270101  # new seed, chosen before any run; Exp5 used 20261231
REPS = 200_000
FAMILIES = 6
CHUNK_REPS = 5_000
M_VALUES = [24, 52]
SD_VALUES = [2.0, 3.0, 4.0]
CAP_VALUES = [None, 128]
# (label, kind, skewness); skewness 0 lognormal = normal limit.
# Shape index in this list is part of the RNG stream definition.
SHAPES = [("lognormal_skew0", "lognormal", 0.0),
          ("lognormal_skew0.05", "lognormal", 0.05),
          ("lognormal_skew0.1", "lognormal", 0.1),
          ("lognormal_skew0.15", "lognormal", 0.15),
          ("lognormal_skew0.25", "lognormal", 0.25),
          ("lognormal_skew0.5", "lognormal", 0.5),
          ("lognormal_skew1", "lognormal", 1.0),
          ("t5_scaled_sd1", "t5", None)]
RULES = ["a_stein_0.85pct", "b_stein_0.4pct", "c_stein_0.85pct_johnson"]
ALPHA = {"a_stein_0.85pct": 0.0085, "b_stein_0.4pct": 0.004,
         "c_stein_0.85pct_johnson": 0.0085}  # c uses a's sample size
SCENARIOS = [("zero", 0.0), ("harm-1.5", -1.5), ("harm-2", -2.0)]
FLOOR_PP = 1.0
T5_DF = 5
T5_SCALE = math.sqrt(5.0 / 3.0)  # Var(T_5) = 5/3; divide to get SD 1


def stein_mult(m, alpha):
    """Exp5/PR6 exact: mult = t^2, t one-sided alpha point, df m-1."""
    t = stats.t.ppf(1.0 - alpha, m - 1)
    return float(t * t)


def lognormal_params(skew):
    """u solves u^3+3u=g; a=sqrt(log(1+u^2)). Standardized draw:
    (exp(aZ-a^2/2)-1)/u has mean 0, variance 1, skewness g (g > 0)."""
    g = skew
    disc = math.sqrt((g / 2.0) ** 2 + 1.0)
    u = (g / 2.0 + disc) ** (1.0 / 3.0) - (disc - g / 2.0) ** (1.0 / 3.0)
    a = math.sqrt(math.log(1.0 + u * u))
    return u, a


def draw_standardized(rng, kind, skew, size):
    if kind == "t5":
        return rng.standard_t(T5_DF, size) / T5_SCALE
    z = rng.standard_normal(size)
    if skew == 0.0:
        return z
    u, a = lognormal_params(skew)
    return (np.exp(a * z - 0.5 * a * a) - 1.0) / u


def johnson_t(xbar, s, k, n):
    """Johnson (1978) modified t, mu0=0, all over all n seeds.

    xbar: sample mean (pp); s: sample SD, denominator n-1 (pp);
    k: sample third central moment, denominator n (pp^3); n: sample size.
    t_J = [xbar + k/(6 s^2 n) + k xbar^2/(3 s^4)] * sqrt(n) / s.
    Vectorized; s == 0 gives -inf/+inf/0 by the sign of xbar.
    """
    xbar = np.asarray(xbar, dtype=np.float64)
    s = np.asarray(s, dtype=np.float64)
    k = np.asarray(k, dtype=np.float64)
    n = np.asarray(n, dtype=np.float64)
    out = np.zeros(np.broadcast(xbar, s, k, n).shape, dtype=np.float64)
    pos = s > 0
    if np.any(pos):
        xb, ss, kk, nn = (np.broadcast_to(v, out.shape)[pos]
                          for v in (xbar, s, k, n))
        out[pos] = (xb + kk / (6.0 * ss ** 2 * nn)
                    + kk * xb ** 2 / (3.0 * ss ** 4)) * np.sqrt(nn) / ss
    if np.any(~pos):
        xb = np.broadcast_to(xbar, out.shape)[~pos]
        out[~pos] = np.where(xb < 0, -np.inf, np.where(xb > 0, np.inf, 0.0))
    return out


class CritTable:
    """t(0.9915, n-1) lookup by n, extended on demand (deterministic)."""

    def __init__(self):
        self.table = np.zeros(2)  # index by n; n >= 2 in this design
        self.extend(4096)

    def extend(self, n_max):
        if n_max < len(self.table):
            return
        start = len(self.table)
        vals = stats.t.ppf(0.9915, np.arange(start, n_max + 1) - 1)
        self.table = np.concatenate([self.table, np.atleast_1d(vals)])

    def __call__(self, n):
        n_max = int(np.max(n))
        self.extend(n_max)
        return self.table[n]


def run_task(task):
    """One (shape, m) task. Returns per-cell accumulators as cell dicts."""
    shape_idx, m = task
    label, kind, skew = SHAPES[shape_idx]
    mults = {r: stein_mult(m, ALPHA[r]) for r in RULES}
    crit = CritTable()
    rng = np.random.default_rng(
        np.random.SeedSequence([MASTER_SEED, shape_idx, m]))
    # acc[(sd, cap, rule, scenario)] =
    #   [joint_flag, family0_flag, any_over_cap, total_seeds_sum,
    #    total_seeds_sumsq]
    acc = {(sd, cap, rule, scen): [0, 0, 0, 0, 0.0]
           for sd in SD_VALUES for cap in CAP_VALUES for rule in RULES
           for scen, _ in SCENARIOS}
    max_mult = max(mults.values())  # rule (b)
    max_sd = max(SD_VALUES)
    done = 0
    while done < REPS:
        r = min(CHUNK_REPS, REPS - done)
        f = r * FAMILIES
        first = draw_standardized(rng, kind, skew, (f, m))
        sum1_first = first.sum(axis=1)
        sum2_first = (first ** 2).sum(axis=1)
        sum3_first = (first ** 3).sum(axis=1)
        s_std = first.std(axis=1, ddof=1)
        del first
        # largest top-up any cell in this task can require
        n_max = np.maximum(m, np.ceil(max_mult * (max_sd * s_std) ** 2)
                           ).astype(np.int64)
        k_max = n_max - m
        total_top = int(k_max.sum())
        if total_top > 0:
            top = draw_standardized(rng, kind, skew, total_top)
            cum = []
            for power in (1, 2, 3):
                c = np.empty(total_top + 1, dtype=np.float64)
                c[0] = 0.0
                np.cumsum(top ** power, out=c[1:])
                cum.append(c)
            del top
        else:
            cum = [np.zeros(1, dtype=np.float64)] * 3
        starts = np.zeros(f, dtype=np.int64)
        if f > 1:
            np.cumsum(k_max[:-1], out=starts[1:])
        for sd in SD_VALUES:
            s_first = sd * s_std
            # rules a and c share n_req; b has its own (larger) multiplier
            for size_rule in ("a_stein_0.85pct", "b_stein_0.4pct"):
                n_req = np.maximum(
                    m, np.ceil(mults[size_rule] * s_first ** 2)
                ).astype(np.int64)
                rules_here = (["a_stein_0.85pct", "c_stein_0.85pct_johnson"]
                              if size_rule == "a_stein_0.85pct"
                              else ["b_stein_0.4pct"])
                for cap in CAP_VALUES:
                    n_act = n_req if cap is None else np.minimum(n_req, cap)
                    kk = n_act - m
                    s1 = sum1_first + (cum[0][starts + kk] - cum[0][starts])
                    s2 = sum2_first + (cum[1][starts + kk] - cum[1][starts])
                    s3 = sum3_first + (cum[2][starts + kk] - cum[2][starts])
                    mean_y = s1 / n_act
                    m2_y = s2 / n_act - mean_y ** 2
                    var_y = n_act / (n_act - 1) * np.maximum(m2_y, 0.0)
                    k_y = s3 / n_act - 3.0 * mean_y * (s2 / n_act) \
                        + 2.0 * mean_y ** 3
                    s_pp = sd * np.sqrt(var_y)
                    k_pp = sd ** 3 * k_y
                    total_seeds = n_act.reshape(r, FAMILIES).sum(axis=1)
                    over_any = None
                    if cap is not None:
                        over_any = (n_req > cap).reshape(r, FAMILIES) \
                            .any(axis=1)
                    for scen, delta in SCENARIOS:
                        # family 0 shifted by delta, other five unshifted
                        xbar = (sd * mean_y).reshape(r, FAMILIES).copy()
                        xbar[:, 0] += delta
                        xbar_flat = xbar.reshape(f)
                        for rule in rules_here:
                            if rule == "c_stein_0.85pct_johnson":
                                t_j = johnson_t(xbar_flat, s_pp, k_pp, n_act)
                                flag = ((xbar_flat < -FLOOR_PP)
                                        & (t_j < -crit(n_act)))
                            else:
                                flag = xbar_flat < -FLOOR_PP
                            flag = flag.reshape(r, FAMILIES)
                            a = acc[(sd, cap, rule, scen)]
                            a[0] += int(flag.any(axis=1).sum())
                            a[1] += int(flag[:, 0].sum())
                            if over_any is not None:
                                a[2] += int(over_any.sum())
                            a[3] += int(total_seeds.sum())
                            a[4] += float((total_seeds.astype(np.float64)
                                           ** 2).sum())
        done += r
    cells = []
    for (sd, cap, rule, scen), (jc, f0c, oc, ts, ts2) in acc.items():
        p_joint = jc / REPS
        p_f0 = f0c / REPS
        mean_total = ts / REPS
        var_total = max(ts2 / REPS - mean_total ** 2, 0.0)
        cells.append({
            "shape": label, "kind": kind, "skewness": skew, "m": m,
            "sd_pp": sd, "cap": cap, "rule": rule, "scenario": scen,
            "reps": REPS,
            "joint_flag_count": jc, "joint_flag_rate": p_joint,
            "joint_mc_se": math.sqrt(p_joint * (1.0 - p_joint) / REPS),
            "family0_flag_count": f0c, "family0_flag_rate": p_f0,
            "family0_mc_se": math.sqrt(p_f0 * (1.0 - p_f0) / REPS),
            "p_any_over_cap": (oc / REPS) if cap is not None else None,
            "p_any_over_cap_mc_se": (
                math.sqrt((oc / REPS) * (1.0 - oc / REPS) / REPS)
                if cap is not None else None),
            "mean_total_seeds": mean_total,
            "mean_total_seeds_mc_se": math.sqrt(var_total / REPS),
        })
    return cells


def decision_summary(cells):
    """Pre-registered decision rules; pure function of the cell table."""
    skew_grid = [s for _, kind, s in SHAPES if kind == "lognormal"]

    def false_joint(rule, skew):
        return [c["joint_flag_rate"] for c in cells
                if c["rule"] == rule and c["scenario"] == "zero"
                and c["cap"] is None and c["kind"] == "lognormal"
                and c["skewness"] == skew]

    summary = {"rules": {}}
    for rule in RULES:
        tolerance = None
        for g in skew_grid:  # ascending; stop at first failure
            rates = false_joint(rule, g)
            if rates and all(rate <= 0.052 for rate in rates):
                tolerance = g
            else:
                break
        det = [c["family0_flag_rate"] for c in cells
               if c["rule"] == rule and c["scenario"] == "harm-1.5"
               and c["cap"] is None and c["kind"] == "lognormal"
               and c["skewness"] == 0.0]
        candidate = bool(tolerance is not None and tolerance >= 0.5
                         and det and all(d >= 0.80 for d in det))
        summary["rules"][rule] = {
            "skew_tolerance": tolerance,
            "harm-1.5_detection_normal_uncapped_min": min(det) if det else None,
            "candidate": candidate,
        }
    rates_a_025 = false_joint("a_stein_0.85pct", 0.25)
    summary["hypothesis_a_exceeds_5.2pct_at_skew0.25"] = bool(
        rates_a_025 and max(rates_a_025) > 0.052)
    summary["rule_a_max_joint_false_at_skew0.25"] = (
        max(rates_a_025) if rates_a_025 else None)
    sanity = [c for c in cells
              if c["rule"] == "a_stein_0.85pct"
              and c["scenario"] == "harm-2" and c["cap"] is None
              and c["kind"] == "lognormal" and c["skewness"] == 0.0]
    summary["sanity_rule_a_harm-2_detection_normal_uncapped"] = [
        {"m": c["m"], "sd_pp": c["sd_pp"],
         "detection": c["family0_flag_rate"],
         "mc_se": c["family0_mc_se"],
         "at_least_99.15pct_within_mc_se": bool(
             c["family0_flag_rate"] + c["family0_mc_se"] >= 0.9915)}
        for c in sorted(sanity, key=lambda c: (c["m"], c["sd_pp"]))]
    candidates = [r for r in RULES if summary["rules"][r]["candidate"]]
    summary["candidates"] = candidates
    summary["verdict"] = (
        "candidate rule(s): " + ", ".join(candidates)
        + "; any 5% claim remains conditional on skewness at or below the "
          "measured tolerance, tested m/SD range, and no binding cap"
        if candidates else
        "no rule supports an unconditional 5% claim")
    return summary


def dry_run():
    print("DRY RUN: design grid and deterministic constants only.")
    print("No random draws, no rates computed.")
    print(f"master_seed={MASTER_SEED} reps/cell={REPS} families={FAMILIES} "
          f"chunk_reps={CHUNK_REPS}")
    print(f"m={M_VALUES} sd_pp={SD_VALUES} caps={CAP_VALUES}")
    print(f"shapes={[s[0] for s in SHAPES]}")
    print(f"rules={RULES} scenarios={[s[0] for s in SCENARIOS]}")
    n_cells = (len(SHAPES) * len(M_VALUES) * len(SD_VALUES)
               * len(CAP_VALUES) * len(RULES) * len(SCENARIOS))
    print(f"cells={n_cells}")
    for m in M_VALUES:
        for rule in RULES:
            print(f"m={m} {rule}: alpha={ALPHA[rule]} "
                  f"stein t^2={stein_mult(m, ALPHA[rule]):.6f} (df={m - 1})")
    for _, kind, g in SHAPES:
        if kind == "lognormal" and g > 0:
            u, a = lognormal_params(g)
            print(f"skew={g}: u={u:.6f} a={a:.6f}")
    print(f"t5: df={T5_DF} scale divisor sqrt(5/3)={T5_SCALE:.6f}")


def smoke():
    """Deterministic unit checks only: no random draws, no rates."""
    # Johnson t on a hand example: x = [-2, -1, 0, 1] (pp), n = 4.
    x = np.array([-2.0, -1.0, 0.0, 1.0])
    xbar = x.mean()                       # -0.5
    s = x.std(ddof=1)                     # sqrt(5/3)
    k = float(((x - xbar) ** 3).mean())   # denominator n
    expected = (xbar + k / (6 * s ** 2 * 4)
                + k * xbar ** 2 / (3 * s ** 4)) * math.sqrt(4) / s
    got = float(johnson_t(xbar, s, k, 4))
    assert abs(got - expected) < 1e-12, (got, expected)
    # k = 0 reduces to the ordinary t statistic.
    assert abs(float(johnson_t(-1.5, 2.0, 0.0, 25))
               - (-1.5 * math.sqrt(25) / 2.0)) < 1e-12
    # Positive third moment makes t_J less negative (gate harder to pass).
    assert float(johnson_t(-1.5, 2.0, 3.0, 25)) > float(
        johnson_t(-1.5, 2.0, 0.0, 25))
    # s = 0 edge cases.
    assert float(johnson_t(-1.0, 0.0, 0.0, 10)) == -np.inf
    assert float(johnson_t(1.0, 0.0, 0.0, 10)) == np.inf
    # Stein multipliers: 0.4% rule larger than 0.85%; both shrink toward the
    # normal quantile as m grows.
    for m in M_VALUES:
        assert stein_mult(m, 0.004) > stein_mult(m, 0.0085) > 1.0
    assert stein_mult(52, 0.0085) < stein_mult(24, 0.0085)
    # Lognormal shape parameters solve u^3 + 3u = g.
    for _, kind, g in SHAPES:
        if kind == "lognormal" and g > 0:
            u, a = lognormal_params(g)
            assert abs(u ** 3 + 3 * u - g) < 1e-12
            assert abs(math.exp(a * a) - (1.0 + u * u)) < 1e-12
    # CritTable matches scipy directly.
    crit = CritTable()
    for n in (24, 52, 128, 5000):
        assert abs(float(crit(np.array([n]))[0])
                   - float(stats.t.ppf(0.9915, n - 1))) < 1e-12
    # Prefix-moment algebra on a fixed array vs direct computation.
    y = np.array([0.3, -1.2, 2.0, -0.4, 0.9, -2.1, 1.1])
    n = len(y)
    s1, s2, s3 = y.sum(), (y ** 2).sum(), (y ** 3).sum()
    mean_y = s1 / n
    var_y = n / (n - 1) * (s2 / n - mean_y ** 2)
    k_y = s3 / n - 3 * mean_y * (s2 / n) + 2 * mean_y ** 3
    assert abs(mean_y - y.mean()) < 1e-12
    assert abs(var_y - y.var(ddof=1)) < 1e-12
    assert abs(k_y - float(((y - y.mean()) ** 3).mean())) < 1e-12
    # Decision logic on fabricated cells (not simulation output): rule a
    # fails at skew 0.25, rule b tolerates 0.5 with detection >= 80%.
    fake = []
    for rule, fail_at in (("a_stein_0.85pct", 0.25),
                          ("b_stein_0.4pct", 1.0),
                          ("c_stein_0.85pct_johnson", 0.1)):
        for _, kind, g in SHAPES:
            if kind != "lognormal":
                continue
            for scen in ("zero", "harm-1.5", "harm-2"):
                fake.append({
                    "rule": rule, "scenario": scen, "cap": None,
                    "kind": kind, "skewness": g, "m": 24, "sd_pp": 2.0,
                    "joint_flag_rate": 0.06 if g >= fail_at else 0.04,
                    "family0_flag_rate": 0.99, "family0_mc_se": 0.001})
    summ = decision_summary(fake)
    assert summ["rules"]["a_stein_0.85pct"]["skew_tolerance"] == 0.15
    assert summ["rules"]["b_stein_0.4pct"]["skew_tolerance"] == 0.5
    assert summ["rules"]["b_stein_0.4pct"]["candidate"] is True
    assert summ["hypothesis_a_exceeds_5.2pct_at_skew0.25"] is True
    print("SMOKE PASS: deterministic unit checks only; "
          "no random draws, no rates computed.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--out", default="exp5b_results.json")
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    args = ap.parse_args()
    if args.dry_run:
        dry_run()
        return
    if args.smoke:
        smoke()
        return
    tasks = [(i, m) for i in range(len(SHAPES)) for m in M_VALUES]
    t0 = time.time()
    cells = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for task_cells in ex.map(run_task, tasks):
            cells.extend(task_cells)
            print(f"task done: {task_cells[0]['shape']} "
                  f"m={task_cells[0]['m']} elapsed={time.time() - t0:.1f}s",
                  flush=True)
    cells.sort(key=lambda c: (c["shape"], c["m"], c["sd_pp"],
                              -1 if c["cap"] is None else c["cap"],
                              c["rule"], c["scenario"]))
    expected = (len(SHAPES) * len(M_VALUES) * len(SD_VALUES)
                * len(CAP_VALUES) * len(RULES) * len(SCENARIOS))
    assert len(cells) == expected, (len(cells), expected)
    out = {
        "experiment": "9 (Exp5b)",
        "label": "new synthetic design analysis, synthetic only, "
                 "not E1 evidence",
        "protocol": "EXP5B_FLOOR_RULE_PROTOCOL.md",
        "master_seed": MASTER_SEED, "reps_per_cell": REPS,
        "families": FAMILIES, "chunk_reps": CHUNK_REPS,
        "numpy_version": np.__version__,
        "runtime_seconds": time.time() - t0,
        "decision_summary": decision_summary(cells),
        "cells": cells,
    }
    with open(args.out, "w") as fh:
        json.dump(out, fh, indent=1)
    print(f"wrote {args.out}: {len(cells)} cells, "
          f"{out['runtime_seconds']:.1f}s")
    print(json.dumps(out["decision_summary"], indent=1))


if __name__ == "__main__":
    main()
