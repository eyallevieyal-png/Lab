#!/usr/bin/env python3
"""Static admission Stage A (board debates 42/43, protocol
STAGE_A_PROTOCOL.md in this directory).

Exploratory simulation, synthetic development traces only, CPU/$0.
E1 stays BLOCKED, Admission-First stays FAIL, no held-out data.

Usage:
  python3 stage_a.py --gates
  python3 stage_a.py --run raw_counters.json [--jobs N]
  python3 stage_a.py --analyze raw_counters.json --raw-sha256 HEX

--run re-runs the gates first and aborts if either fails. It writes raw
counters only; analysis is a separate step that requires the sha256 of
the raw file as uploaded to Git before analysis.
"""
import hashlib
import importlib.util
import json
import math
import os
import statistics
import sys
import time
from collections import OrderedDict
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
SIM_PATH = os.path.join(HERE, "..", "e1-depth-aware-admission",
                        "exp6b_generator_simulator.py")
# Local staging fallback (same file, verified by sha256 before upload).
if not os.path.exists(SIM_PATH):
    SIM_PATH = os.environ.get("EXP6B_SIMULATOR", SIM_PATH)

spec = importlib.util.spec_from_file_location("exp6b", SIM_PATH)
sim = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sim)

C = 4096
CELLS = [("D2", [2103, 2104, 2105, 2106, 2107, 2108]),
         ("D3", [3103, 3104, 3105, 3106, 3107, 3108])]
DRIFTS = [("on", False), ("off", True)]  # rotation_zero flag
T95_DF5 = 2.5705818366147395

# Committed Exp8 static counters, D3 3101/3102 (exp8_results.json).
EXP8_STATIC = {
    3101: dict(scored_requests=180000, saved_w=36698842,
               total_w=175685852, saved_w1_general=2634178,
               hit_blocks=2634178, total_len=7581904, full_hits=24732,
               admissions=114461, bypasses=4984691, evictions=110365,
               already_present_suffix=403127, accesses=8423157,
               max_cache=4096, bound_violations=0,
               csr=0.20888900035046648,
               block_hit_rate=0.3474296166240037,
               w1_general_equals_hit=True, bounds_ok=True),
    3102: dict(scored_requests=180000, saved_w=32324050,
               total_w=172534603, saved_w1_general=2543838,
               hit_blocks=2543838, total_len=7517389, full_hits=24426,
               admissions=128548, bypasses=4985354, evictions=124452,
               already_present_suffix=418550, accesses=8348101,
               max_cache=4096, bound_violations=0,
               csr=0.18734821559243975,
               block_hit_rate=0.33839382264240947,
               w1_general_equals_hit=True, bounds_ok=True),
}


def run_static_exact(paths, capacity, snapshot_every=None,
                     parent_map=None, trunk_path=None):
    """Static admission m=1 with exact per-block counts.

    Mirrors sim.run_admission(depth_aware=False) step for step: score,
    count every block in the path and refresh cached blocks in path
    order, halve all counts when accesses cross each 10*capacity
    boundary, then decide suffix admissions (admit iff exact candidate
    count > exact victim count). Only the count source differs.
    """
    c = sim.new_counters()
    cache = OrderedDict()
    counts = {}
    accesses = 0
    next_halve = 10 * capacity
    snapshots = [] if snapshot_every else None
    for i, (path, scored) in enumerate(paths):
        h = sim.hit_depth(path, cache)
        sim.score(c, h, len(path), scored)
        for b in path:
            counts[b] = counts.get(b, 0) + 1
            if b in cache:
                cache.move_to_end(b)
        accesses += len(path)
        c["accesses"] = accesses
        while accesses >= next_halve:
            counts = {b: v >> 1 for b, v in counts.items() if v > 1}
            next_halve += 10 * capacity
        for j in range(h, len(path)):
            b = path[j]
            if b in cache:
                cache.move_to_end(b)
                c["already_present_suffix"] += 1
            elif len(cache) < capacity:
                cache[b] = None
                c["admissions"] += 1
            else:
                victim = next(iter(cache))
                if counts.get(b, 0) > counts.get(victim, 0):
                    del cache[victim]
                    c["evictions"] += 1
                    cache[b] = None
                    c["admissions"] += 1
                else:
                    c["bypasses"] += 1
        if len(cache) > c["max_cache"]:
            c["max_cache"] = len(cache)
        if snapshot_every and (i + 1) % snapshot_every == 0:
            snapshots.append(sim.orphan_share(set(cache), parent_map,
                                              trunk_path))
    return dict(counters=sim.finish(c, capacity),
                orphan=sim.orphan_summary(snapshots) if snapshots else None)


def naive_static_exact(paths, capacity):
    """Independent list-based exact-count static admission (gate G2).

    Shares only the protocol constants (halving every 10*capacity
    accesses, admit iff candidate > victim) with run_static_exact.
    Cache is a plain list, LRU first; counts are a plain dict halved
    in full (zeros kept)."""
    c = sim.new_counters()
    cache = []
    counts = {}
    accesses = 0
    next_halve = 10 * capacity
    for path, scored in paths:
        h = 0
        for b in path:
            if b in cache:
                h += 1
            else:
                break
        sim.score(c, h, len(path), scored)
        for b in path:
            counts[b] = counts.get(b, 0) + 1
            if b in cache:
                cache.remove(b)
                cache.append(b)
        accesses += len(path)
        c["accesses"] = accesses
        while accesses >= next_halve:
            for b in list(counts):
                counts[b] //= 2
            next_halve += 10 * capacity
        for b in path[h:]:
            if b in cache:
                cache.remove(b)
                cache.append(b)
                c["already_present_suffix"] += 1
            elif len(cache) < capacity:
                cache.append(b)
                c["admissions"] += 1
            else:
                victim = cache[0]
                if counts.get(b, 0) > counts.get(victim, 0):
                    cache.pop(0)
                    c["evictions"] += 1
                    cache.append(b)
                    c["admissions"] += 1
                else:
                    c["bypasses"] += 1
        if len(cache) > c["max_cache"]:
            c["max_cache"] = len(cache)
    return sim.finish(c, capacity)


def gates():
    out = {}
    # G1: committed Exp8 D3 static counters, exact field match.
    g1 = {}
    for seed in (3101, 3102):
        tr = sim.generate("D3", seed)
        got = sim.run_admission(sim.iter_paths(tr), C, False)["counters"]
        g1[seed] = (got == EXP8_STATIC[seed])
        if not g1[seed]:
            g1[f"{seed}_diff"] = {k: (got.get(k), EXP8_STATIC[seed].get(k))
                                  for k in EXP8_STATIC[seed]
                                  if got.get(k) != EXP8_STATIC[seed].get(k)}
    out["G1_exp8_static_counters_exact"] = g1
    # G2: exact-count arm vs naive, small capacities, known seeds.
    g2 = {}
    for family, seed in (("D2", 2101), ("D3", 3101)):
        tr = sim.generate(family, seed, n_requests=2000, warmup=200)
        paths = list(sim.iter_paths(tr))
        for cap in (16, 64):
            fast = run_static_exact(iter(paths), cap)["counters"]
            slow = naive_static_exact(list(paths), cap)
            g2[f"{family}{seed}_C{cap}"] = (fast == slow)
    out["G2_exact_vs_naive"] = g2
    out["pass"] = all(v is True for g in (g1, g2) for v in g.values()
                      if isinstance(v, bool))
    return out


def one_trace(job):
    family, seed, drift, rotation_zero = job
    t0 = time.perf_counter()
    tr = sim.generate(family, seed, rotation_zero=rotation_zero)
    parent_map = sim.build_parent_map(tr)
    snap = tr.n_requests // sim.EPOCHS
    kw = dict(snapshot_every=snap, parent_map=parent_map,
              trunk_path=tr.trunk_path)
    arms = {}
    arms["lru"] = sim.run_lru(sim.iter_paths(tr), C, **kw)
    arms["static_m1"] = sim.run_admission(sim.iter_paths(tr), C, False, **kw)
    arms["static_exact_m1"] = run_static_exact(sim.iter_paths(tr), C, **kw)
    arms["arc"] = sim.run_arc(sim.iter_paths(tr), C, **kw)
    _belady, _bo, unlimited = sim.run_belady_and_unlimited(
        tr, C, snapshot_every=snap, parent_map=parent_map)
    arms["unlimited"] = dict(counters=unlimited, orphan=None)
    return dict(family=family, seed=seed, drift=drift,
                trace_hash=tr.hash,
                realised_one_hit=tr.realised_one_hit,
                replacement_events=tr.replacement_events,
                arms={k: dict(counters=v["counters"], orphan=v["orphan"])
                      for k, v in arms.items()},
                runtime_s=time.perf_counter() - t0)


def run(jobs_n):
    g = gates()
    print(json.dumps({"gates": g}, indent=1), flush=True)
    if not g["pass"]:
        raise SystemExit("GATE FAILURE: no Stage A compute under this "
                         "protocol version")
    jobs = [(fam, seed, drift, rz) for fam, seeds in CELLS
            for drift, rz in DRIFTS for seed in seeds]
    if jobs_n > 1:
        with Pool(jobs_n) as pool:
            traces = pool.map(one_trace, jobs)
    else:
        traces = [one_trace(j) for j in jobs]
    traces.sort(key=lambda t: (t["family"], t["drift"], t["seed"]))
    return dict(experiment="static-admission-stage-a",
                label="exploratory simulation, synthetic dev traces",
                capacity=C, gates=g, traces=traces)


def paired(diffs):
    n = len(diffs)
    mean = statistics.fmean(diffs)
    sd = statistics.stdev(diffs) if n > 1 else 0.0
    half = T95_DF5 * sd / math.sqrt(n) if n == 6 else float("nan")
    return dict(n=n, mean_pp=100 * mean, sd_pp=100 * sd,
                ci95_pp=[100 * (mean - half), 100 * (mean + half)])


def analyze(raw):
    cells = {}
    for fam, seeds in CELLS:
        for drift, _rz in DRIFTS:
            rows = [t for t in raw["traces"] if t["family"] == fam
                    and t["drift"] == drift]
            assert [t["seed"] for t in rows] == seeds, (fam, drift)
            csr = {arm: [t["arms"][arm]["counters"]["csr"] for t in rows]
                   for arm in ("lru", "static_m1", "static_exact_m1",
                               "arc", "unlimited")}
            head = paired([u - l for u, l in zip(csr["unlimited"],
                                                 csr["lru"])])
            gain = paired([s - l for s, l in zip(csr["static_m1"],
                                                 csr["lru"])])
            cell = dict(
                mean_csr={k: statistics.fmean(v) for k, v in csr.items()},
                headroom_unlimited_minus_lru=head,
                static_minus_lru=gain,
                exact_minus_lru=paired(
                    [e - l for e, l in zip(csr["static_exact_m1"],
                                           csr["lru"])]),
                exact_minus_static=paired(
                    [e - s for e, s in zip(csr["static_exact_m1"],
                                           csr["static_m1"])]),
                arc_minus_lru=paired(
                    [a - l for a, l in zip(csr["arc"], csr["lru"])]),
                orphan_mean={arm: statistics.fmean(
                    [t["arms"][arm]["orphan"]["mean"] for t in rows])
                    for arm in ("lru", "static_m1", "static_exact_m1",
                                "arc")},
                informative=head["mean_pp"] >= 1.0,
                positive=(gain["mean_pp"] > 0
                          and gain["ci95_pp"][0] > 0))
            if cell["informative"]:
                cell["share_static"] = (gain["mean_pp"]
                                        / head["mean_pp"])
                cell["share_arc"] = (cell["arc_minus_lru"]["mean_pp"]
                                     / head["mean_pp"])
            cells[f"{fam}_drift_{drift}"] = cell
    inf = [c for c in cells.values() if c["informative"]]
    if not inf:
        label, most = "NO VERDICT (no informative cells)", "NO VERDICT"
    else:
        pos = sum(c["positive"] for c in inf)
        label = ("POSITIVE-ALL" if pos == len(inf) else
                 "CONDITIONAL" if pos else "NOT SUPPORTED")
        below = sum(c["share_static"] < 0.50 for c in inf)
        most = ("FALSIFIED (share<0.50 in majority of informative "
                "cells)" if below * 2 > len(inf) else
                "NOT FALSIFIED by the majority-share rule")
    return dict(cells=cells, stage_a_label=label,
                most_of_benefit=most,
                note="per-cell 95% t intervals, df=5, no multiplicity "
                     "correction; ROBUST not claimable from Stage A")


def main(argv):
    if "--gates" in argv:
        g = gates()
        print(json.dumps(g, indent=1))
        return 0 if g["pass"] else 1
    if "--run" in argv:
        out_path = argv[argv.index("--run") + 1]
        jobs_n = int(argv[argv.index("--jobs") + 1]) if "--jobs" in argv else 1
        raw = run(jobs_n)
        with open(out_path, "w") as f:
            json.dump(raw, f, indent=1, sort_keys=True)
        print("raw written:", out_path)
        print("sha256:", hashlib.sha256(
            open(out_path, "rb").read()).hexdigest())
        return 0
    if "--analyze" in argv:
        path = argv[argv.index("--analyze") + 1]
        want = argv[argv.index("--raw-sha256") + 1]
        got = hashlib.sha256(open(path, "rb").read()).hexdigest()
        if got != want:
            raise SystemExit(f"raw sha256 mismatch: {got} != {want}")
        print(json.dumps(analyze(json.load(open(path))), indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
