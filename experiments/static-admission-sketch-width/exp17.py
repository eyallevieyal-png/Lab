#!/usr/bin/env python3
"""Experiment 17: sketch-width sweep for static admission.

Protocol: PROTOCOL.md in this directory (board task 825). Exploratory
simulation, synthetic development traces only, CPU/$0, 0 GPU. E1 stays
BLOCKED, Admission-First stays FAIL, Stage A unchanged, no held-out.

Usage:
  python3 exp17.py --gates
  python3 exp17.py --run raw_counters_exp17.json [--jobs N]
  python3 exp17.py --analyze raw_counters_exp17.json --raw-sha256 HEX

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
CELLS = [("D2", [2109, 2110, 2111, 2112, 2113, 2114]),
         ("D3", [3109, 3110, 3111, 3112, 3113, 3114])]
T95_DF5 = 2.5705818366147395
ARMS = ("lru", "static_wC", "static_w4C", "static_w16C",
        "static_exact_m1", "arc", "belady", "unlimited")


def run_static_sketch(paths, capacity, width, snapshot_every=None,
                      parent_map=None, trunk_path=None):
    """Static admission m=1, 4-row sketch of the given row width.

    Mirrors sim.run_admission(depth_aware=False) step for step; the
    only change is sketch row width (run_admission fixes width =
    capacity). Halving every 10*capacity accesses regardless of width.
    Admit iff candidate estimate > victim estimate.
    """
    c = sim.new_counters()
    cache = OrderedDict()
    sketch = [[0] * width for _ in range(4)]
    accesses = 0
    next_halve = 10 * capacity
    bucket_cache = {}
    snapshots = [] if snapshot_every else None

    def buckets_for(b):
        if sim.unique_of(b) < sim.ONEHIT_UNIQUE_START:
            got = bucket_cache.get(b)
            if got is None:
                got = sim.sketch_buckets(b, width)
                bucket_cache[b] = got
            return got
        return sim.sketch_buckets(b, width)

    for i, (path, scored) in enumerate(paths):
        h = sim.hit_depth(path, cache)
        sim.score(c, h, len(path), scored)
        path_buckets = []
        s0, s1, s2, s3 = sketch
        for b in path:
            bk = buckets_for(b)
            path_buckets.append(bk)
            s0[bk[0]] += 1
            s1[bk[1]] += 1
            s2[bk[2]] += 1
            s3[bk[3]] += 1
            if b in cache:
                cache.move_to_end(b)
        accesses += len(path)
        c["accesses"] = accesses
        while accesses >= next_halve:
            sketch[:] = [[x >> 1 for x in row] for row in sketch]
            next_halve += 10 * capacity
        s0, s1, s2, s3 = sketch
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
                bk = path_buckets[j]
                vb = buckets_for(victim)
                cand = min(s0[bk[0]], s1[bk[1]], s2[bk[2]], s3[bk[3]])
                vict = min(s0[vb[0]], s1[vb[1]], s2[vb[2]], s3[vb[3]])
                if cand > vict:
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


def run_static_exact(paths, capacity, snapshot_every=None,
                     parent_map=None, trunk_path=None):
    """Static admission m=1 with exact per-block counts (Exp15 arm,
    copied unchanged from stage_a.py). Halving every 10*capacity."""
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


def naive_static_sketch(paths, capacity, width):
    """Independent list-based sketch static admission (gate G2).

    Shares only the protocol constants (hash via sim.sketch_buckets,
    halving every 10*capacity accesses, admit iff candidate > victim)
    with run_static_sketch. Cache is a plain list, LRU first."""
    c = sim.new_counters()
    cache = []
    sketch = [[0] * width for _ in range(4)]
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
            bk = sim.sketch_buckets(b, width)
            for r in range(4):
                sketch[r][bk[r]] += 1
            if b in cache:
                cache.remove(b)
                cache.append(b)
        accesses += len(path)
        c["accesses"] = accesses
        while accesses >= next_halve:
            sketch = [[x // 2 for x in row] for row in sketch]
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
                bk = sim.sketch_buckets(b, width)
                vb = sim.sketch_buckets(victim, width)
                cand = min(sketch[r][bk[r]] for r in range(4))
                vict = min(sketch[r][vb[r]] for r in range(4))
                if cand > vict:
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
    # G1: width C at C=4096 equals run_admission exactly (known seed).
    tr = sim.generate("D3", 3101)
    ref = sim.run_admission(sim.iter_paths(tr), C, False)["counters"]
    got = run_static_sketch(sim.iter_paths(tr), C, C)["counters"]
    out["G1_widthC_equals_run_admission_D3_3101"] = (got == ref)
    if got != ref:
        out["G1_diff"] = {k: (got.get(k), ref.get(k)) for k in ref
                          if got.get(k) != ref.get(k)}
    # G2: wider arms vs naive, small capacities, known seeds.
    g2 = {}
    for family, seed in (("D2", 2101), ("D3", 3101)):
        tr = sim.generate(family, seed, n_requests=2000, warmup=200)
        paths = list(sim.iter_paths(tr))
        for cap in (16, 64):
            for mult in (4, 16):
                width = mult * cap
                fast = run_static_sketch(iter(paths), cap,
                                         width)["counters"]
                slow = naive_static_sketch(list(paths), cap, width)
                g2[f"{family}{seed}_C{cap}_w{mult}C"] = (fast == slow)
    out["G2_wider_vs_naive"] = g2
    out["pass"] = (out["G1_widthC_equals_run_admission_D3_3101"] is True
                   and all(v is True for v in g2.values()))
    return out


def one_trace(job):
    family, seed = job
    t0 = time.perf_counter()
    tr = sim.generate(family, seed, rotation_zero=False)
    parent_map = sim.build_parent_map(tr)
    snap = tr.n_requests // sim.EPOCHS
    kw = dict(snapshot_every=snap, parent_map=parent_map,
              trunk_path=tr.trunk_path)
    arms = {}
    arms["lru"] = sim.run_lru(sim.iter_paths(tr), C, **kw)
    arms["static_wC"] = run_static_sketch(sim.iter_paths(tr), C, C, **kw)
    arms["static_w4C"] = run_static_sketch(sim.iter_paths(tr), C, 4 * C,
                                           **kw)
    arms["static_w16C"] = run_static_sketch(sim.iter_paths(tr), C, 16 * C,
                                            **kw)
    arms["static_exact_m1"] = run_static_exact(sim.iter_paths(tr), C, **kw)
    arms["arc"] = sim.run_arc(sim.iter_paths(tr), C, **kw)
    belady, belady_orphan, unlimited = sim.run_belady_and_unlimited(
        tr, C, snapshot_every=snap, parent_map=parent_map)
    arms["belady"] = dict(counters=belady, orphan=belady_orphan)
    arms["unlimited"] = dict(counters=unlimited, orphan=None)
    return dict(family=family, seed=seed, drift="on",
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
        raise SystemExit("GATE FAILURE: no Exp17 compute under this "
                         "protocol version")
    jobs = [(fam, seed) for fam, seeds in CELLS for seed in seeds]
    if jobs_n > 1:
        with Pool(jobs_n) as pool:
            traces = pool.map(one_trace, jobs)
    else:
        traces = [one_trace(j) for j in jobs]
    traces.sort(key=lambda t: (t["family"], t["seed"]))
    return dict(experiment="static-admission-sketch-width-exp17",
                label="exploratory simulation, synthetic dev traces",
                capacity=C, drift="on", gates=g, traces=traces)


def paired(diffs):
    n = len(diffs)
    mean = statistics.fmean(diffs)
    sd = statistics.stdev(diffs) if n > 1 else 0.0
    half = T95_DF5 * sd / math.sqrt(n) if n == 6 else float("nan")
    return dict(n=n, mean_pp=100 * mean, sd_pp=100 * sd,
                ci95_pp=[100 * (mean - half), 100 * (mean + half)])


def share_interval(shares):
    n = len(shares)
    mean = statistics.fmean(shares)
    sd = statistics.stdev(shares) if n > 1 else 0.0
    half = T95_DF5 * sd / math.sqrt(n) if n == 6 else float("nan")
    return dict(n=n, mean=mean, sd=sd, ci95=[mean - half, mean + half],
                per_seed=shares)


def analyze(raw):
    families = {}
    for fam, seeds in CELLS:
        rows = [t for t in raw["traces"] if t["family"] == fam]
        assert [t["seed"] for t in rows] == seeds, fam
        csr = {arm: [t["arms"][arm]["counters"]["csr"] for t in rows]
               for arm in ARMS}
        head = paired([u - l for u, l in zip(csr["unlimited"],
                                             csr["lru"])])
        fam_out = dict(
            mean_csr={k: statistics.fmean(v) for k, v in csr.items()},
            headroom_unlimited_minus_lru=head,
            informative=head["mean_pp"] >= 1.0,
            contrasts_vs_wC={arm: paired(
                [a - w for a, w in zip(csr[arm], csr["static_wC"])])
                for arm in ("static_w4C", "static_w16C",
                            "static_exact_m1")},
            contrasts_vs_lru={arm: paired(
                [a - l for a, l in zip(csr[arm], csr["lru"])])
                for arm in ARMS if arm != "lru"},
            orphan_mean={arm: statistics.fmean(
                [t["arms"][arm]["orphan"]["mean"] for t in rows])
                for arm in ARMS if arm != "unlimited"},
        )
        # Belady share: ratio of means (label rule) + per-seed mean.
        bel_gain = fam_out["contrasts_vs_lru"]["belady"]["mean_pp"]
        fam_out["belady_share_ratio_of_means"] = (
            bel_gain / head["mean_pp"] if head["mean_pp"] else None)
        fam_out["belady_share_per_seed"] = share_interval(
            [(b - l) / (u - l) for b, l, u in zip(
                csr["belady"], csr["lru"], csr["unlimited"])])
        attainability = (fam_out["belady_share_ratio_of_means"] is not None
                         and fam_out["belady_share_ratio_of_means"] >= 0.50)
        # Rule 2 for exact and 4C.
        rule2 = {}
        for arm in ("static_exact_m1", "static_w4C"):
            shares = [(a - l) / (u - l) for a, l, u in zip(
                csr[arm], csr["lru"], csr["unlimited"])]
            si = share_interval(shares)
            if not fam_out["informative"]:
                label = "NO LABEL (headroom < 1.0pp)"
            elif si["ci95"][0] > 0.50:
                label = "MOST"
            elif si["ci95"][1] < 0.50:
                label = "FALSIFIED"
            else:
                label = "UNRESOLVED"
            if label in ("MOST", "FALSIFIED") and not attainability:
                label += " (attainability not shown: Belady share < 0.50)"
            rule2[arm] = dict(share=si, label=label)
        fam_out["rule2"] = rule2
        families[fam] = fam_out
    # Rule 1, D3 only.
    d3 = families["D3"]["contrasts_vs_wC"]
    denom = d3["static_exact_m1"]
    numer = d3["static_w16C"]
    closure = (numer["mean_pp"] / denom["mean_pp"]
               if denom["mean_pp"] else None)
    if denom["ci95_pp"][0] <= 0:
        verdict = "NO VERDICT (exact-minus-wC lower bound <= 0)"
    elif closure is not None and closure >= 0.50 \
            and numer["ci95_pp"][0] > 0:
        verdict = "WIDTH SUPPORTED"
    elif closure is not None and closure < 0.50:
        verdict = "NOT SUPPORTED"
    else:
        verdict = "UNRESOLVED"
    return dict(families=families,
                rule1_d3=dict(closure=closure,
                              exact_minus_wC=denom,
                              w16C_minus_wC=numer,
                              w4C_minus_wC=d3["static_w4C"],
                              verdict=verdict),
                note="per-family 95% t intervals, df=5, no multiplicity "
                     "correction; 4C and D2 reported without a Rule 1 "
                     "verdict; exploratory simulator only")


def main(argv):
    if "--gates" in argv:
        g = gates()
        print(json.dumps(g, indent=1))
        return 0 if g["pass"] else 1
    if "--run" in argv:
        out_path = argv[argv.index("--run") + 1]
        jobs_n = int(argv[argv.index("--jobs") + 1]) \
            if "--jobs" in argv else 1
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
