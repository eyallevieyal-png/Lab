#!/usr/bin/env python3
"""Experiment 5: blinded top-up multiplier design analysis.

NEW DESIGN ANALYSIS, synthetic data only, not E1 evidence.
Protocol: EXP5_DESIGN_ANALYSIS_PROTOCOL.md (committed before any run).
Board task 184. 0 GPU, $0, CPU only.

--dry-run prints the design grid and deterministic constants only:
no random draws, no breach rates.
"""
import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import stats

MASTER_SEED = 20261231
REPS = 200_000
FAMILIES = 6
CHUNK_REPS = 5_000
M_VALUES = [8, 24, 52]
SD_VALUES = [1.0, 2.0, 3.0, 4.0]
CAP_VALUES = [None, 64, 128]
# (label, skewness); skewness 0 = normal
SHAPES = [("normal", 0.0), ("skew+1", 1.0), ("skew-1", -1.0),
          ("skew+2", 2.0), ("skew-2", -2.0)]
MULT_FIXED = 5.71
ALPHA_ONE_SIDED = 0.0085  # 0.85%
FLOOR_PP = 1.0


def stein_mult(m):
    t = stats.t.ppf(1.0 - ALPHA_ONE_SIDED, m - 1)
    return float(t * t)


def lognormal_params(skew_abs):
    """u solves u^3+3u=g; a=sqrt(log(1+u^2)). Standardized draw:
    (exp(aZ-a^2/2)-1)/u has mean 0, variance 1, skewness g."""
    g = skew_abs
    disc = math.sqrt((g / 2.0) ** 2 + 1.0)
    u = (g / 2.0 + disc) ** (1.0 / 3.0) + (g / 2.0 - disc) ** (1.0 / 3.0) \
        if g / 2.0 - disc >= 0 else \
        (g / 2.0 + disc) ** (1.0 / 3.0) - (disc - g / 2.0) ** (1.0 / 3.0)
    a = math.sqrt(math.log(1.0 + u * u))
    return u, a


def draw_standardized(rng, skew, size):
    z = rng.standard_normal(size)
    if skew == 0.0:
        return z
    u, a = lognormal_params(abs(skew))
    x = (np.exp(a * z - 0.5 * a * a) - 1.0) / u
    if skew < 0:
        x = -x
    return x


def run_task(task):
    """One (shape, m) task. Returns per-cell accumulators."""
    shape_idx, m = task
    label, skew = SHAPES[shape_idx]
    mults = [("5.71", MULT_FIXED), ("stein_t2", stein_mult(m))]
    rng = np.random.default_rng(
        np.random.SeedSequence([MASTER_SEED, shape_idx, m]))
    # accumulators keyed (sd, mult_label, cap): [breach_count, overcap_count,
    # total_seeds_sum]
    acc = {(sd, ml, cap): [0, 0, 0]
           for sd in SD_VALUES for ml, _ in mults for cap in CAP_VALUES}
    max_mult = max(v for _, v in mults)
    max_sd = max(SD_VALUES)
    done = 0
    while done < REPS:
        r = min(CHUNK_REPS, REPS - done)
        f = r * FAMILIES
        first = draw_standardized(rng, skew, (f, m))
        sum_first = first.sum(axis=1)
        s_std = first.std(axis=1, ddof=1)
        del first
        # largest top-up any cell in this task can require
        n_max = np.maximum(m, np.ceil(max_mult * (max_sd * s_std) ** 2)
                           ).astype(np.int64)
        k_max = n_max - m
        total_top = int(k_max.sum())
        if total_top > 0:
            top = draw_standardized(rng, skew, total_top)
            cum = np.empty(total_top + 1, dtype=np.float64)
            cum[0] = 0.0
            np.cumsum(top, out=cum[1:])
            del top
        else:
            cum = np.zeros(1, dtype=np.float64)
        starts = np.zeros(f, dtype=np.int64)
        if f > 1:
            np.cumsum(k_max[:-1], out=starts[1:])
        for sd in SD_VALUES:
            s_first = sd * s_std
            for ml, mult in mults:
                n_req = np.maximum(m, np.ceil(mult * s_first ** 2)
                                   ).astype(np.int64)
                for cap in CAP_VALUES:
                    n_act = n_req if cap is None else np.minimum(n_req, cap)
                    k = n_act - m
                    top_sum = cum[starts + k] - cum[starts]
                    mean_pp = sd * (sum_first + top_sum) / n_act
                    breach = (mean_pp < -FLOOR_PP).reshape(r, FAMILIES)
                    a = acc[(sd, ml, cap)]
                    a[0] += int(breach.any(axis=1).sum())
                    if cap is not None:
                        over = (n_req > cap).reshape(r, FAMILIES)
                        a[1] += int(over.any(axis=1).sum())
                    a[2] += int(n_act.sum())
        done += r
    cells = []
    for (sd, ml, cap), (bc, oc, ts) in sorted(
            acc.items(), key=lambda kv: (kv[0][0], kv[0][1],
                                         -1 if kv[0][2] is None else kv[0][2])):
        p = bc / REPS
        cells.append({
            "shape": label, "skewness": skew, "m": m, "sd_pp": sd,
            "multiplier": ml,
            "multiplier_value": MULT_FIXED if ml == "5.71" else stein_mult(m),
            "cap": cap, "reps": REPS,
            "joint_breach_count": bc, "joint_breach_rate": p,
            "mc_se": math.sqrt(p * (1.0 - p) / REPS),
            "p_any_over_cap": (oc / REPS) if cap is not None else 0.0,
            "mean_total_seeds": ts / REPS,
        })
    return cells


def dry_run():
    print("DRY RUN: design grid and deterministic constants only.")
    print("No random draws, no breach rates computed.")
    print(f"master_seed={MASTER_SEED} reps/cell={REPS} families={FAMILIES} "
          f"chunk_reps={CHUNK_REPS}")
    print(f"m={M_VALUES} sd_pp={SD_VALUES} caps={CAP_VALUES} "
          f"shapes={[s for s, _ in SHAPES]}")
    print(f"cells={len(SHAPES) * len(M_VALUES) * len(SD_VALUES) * 2 * len(CAP_VALUES)}")
    for m in M_VALUES:
        print(f"m={m}: stein t={math.sqrt(stein_mult(m)):.6f} "
              f"t^2={stein_mult(m):.6f} (df={m - 1}, one-sided 0.85%)")
    for g in (1.0, 2.0):
        u, a = lognormal_params(g)
        print(f"skew={g}: u={u:.6f} a={a:.6f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", default="exp5_results.json")
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    args = ap.parse_args()
    if args.dry_run:
        dry_run()
        return
    tasks = [(i, m) for i in range(len(SHAPES)) for m in M_VALUES]
    t0 = time.time()
    cells = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for task_cells in ex.map(run_task, tasks):
            cells.extend(task_cells)
            print(f"task done: {task_cells[0]['shape']} m={task_cells[0]['m']} "
                  f"elapsed={time.time() - t0:.1f}s", flush=True)
    cells.sort(key=lambda c: (c["shape"], c["m"], c["sd_pp"],
                              c["multiplier"],
                              -1 if c["cap"] is None else c["cap"]))
    assert len(cells) == 360, len(cells)
    out = {
        "experiment": 5,
        "label": "new design analysis, synthetic only, not E1 evidence",
        "board_task": 184,
        "master_seed": MASTER_SEED, "reps_per_cell": REPS,
        "families": FAMILIES, "chunk_reps": CHUNK_REPS,
        "numpy_version": np.__version__,
        "runtime_seconds": time.time() - t0,
        "cells": cells,
    }
    with open(args.out, "w") as fh:
        json.dump(out, fh, indent=1)
    print(f"wrote {args.out}: {len(cells)} cells, "
          f"{out['runtime_seconds']:.1f}s")


if __name__ == "__main__":
    main()
