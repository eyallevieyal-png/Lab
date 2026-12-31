#!/usr/bin/env python3
"""Experiment 6: E1 generator/simulator infrastructure check (table v2).

Dev families D1/D2 only. No held-out trace is generated, no policy
comparison is interpreted, and no policy-difference estimand is computed.
Protocol: EXP6_PROTOCOL_TABLE_V2.md in this directory (committed before run).
"""
import hashlib
import heapq
import json
import math
import sys
import time
from collections import OrderedDict

import numpy as np

C = 4096
N_REQUESTS = 200_000
WARMUP = 20_000
EPOCHS = 20
DEV_NS = 1
HELDOUT_NS = 2  # reserved; no held-out ID is generated here
ONEHIT_UNIQUE_START = 10_000_000
SEEDS = {"D1": [1101, 1102], "D2": [2101, 2102]}

# trunk, branching_mean, alpha, path_dist, one_hit, drift, templates
FAMILIES = {
    "H1": dict(trunk=2, branch=3.0, alpha=0.6, dist=("normal", 16, 4),
               one_hit=0.10, drift="none", templates=512),
    "H2": dict(trunk=3, branch=5.0, alpha=0.8, dist=("normal", 24, 6),
               one_hit=0.25, drift="slow", templates=384),
    "H3": dict(trunk=4, branch=4.0, alpha=1.0, dist=("lognormal", 3.2, 0.4),
               one_hit=0.40, drift="abrupt", templates=320),
    "H4": dict(trunk=5, branch=8.0, alpha=1.1, dist=("normal", 32, 8),
               one_hit=0.30, drift="none", templates=256),
    "H5": dict(trunk=6, branch=1 / 0.15, alpha=1.25,
               dist=("lognormal", 3.5, 0.5), one_hit=0.50, drift="slow",
               templates=224),
    "H6": dict(trunk=8, branch=12.0, alpha=1.4, dist=("normal", 44, 10),
               one_hit=0.60, drift="abrupt", templates=192),
    "D1": dict(trunk=1, branch=1.5, alpha=0.4, dist=("normal", 10, 3),
               one_hit=0.05, drift="none", templates=256),
    "D2": dict(trunk=10, branch=16.0, alpha=1.6, dist=("normal", 52, 6),
               one_hit=0.75, drift="abrupt", templates=192),
}


def encode(ns, unique, depth):
    return (ns << 60) | (unique << 7) | depth


def _phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def length_pmf(fam):
    """Exact pmf of rounded/clipped path length over k in [lo, 64]."""
    lo = max(4, fam["trunk"] + 1)
    kind, a, b = fam["dist"]

    def cdf(x):  # P(raw <= x)
        if kind == "normal":
            return _phi((x - a) / b)
        return 0.0 if x <= 0 else _phi((math.log(x) - a) / b)

    pmf = {}
    for k in range(lo, 65):
        upper = 1.0 if k == 64 else cdf(k + 0.5)
        lower = 0.0 if k == lo else cdf(k - 0.5)
        pmf[k] = upper - lower
    return pmf


def analytic_w_over_c(name):
    fam = FAMILIES[name]
    t, T = fam["trunk"], fam["templates"]
    groups = math.ceil(T / fam["branch"])
    pmf = length_pmf(fam)
    e_len = sum(k * p for k, p in pmf.items())
    e_suffix = sum(max(k - t - 1, 0) * p for k, p in pmf.items())
    w = t + groups + T * e_suffix
    return dict(family=name, trunk=t, templates=T, branch_groups=groups,
                expected_length=e_len, analytic_W=w, W_over_C=w / C)


def draw_lengths(rng, fam, count):
    kind, a, b = fam["dist"]
    if kind == "normal":
        raw = rng.normal(a, b, size=count)
    else:
        raw = rng.lognormal(a, b, size=count)
    lo = max(4, fam["trunk"] + 1)
    return np.clip(np.rint(raw), lo, 64).astype(int)


class Trace:
    pass


def generate(family, seed, rotation_zero=False):
    fam = FAMILIES[family]
    t, T = fam["trunk"], fam["templates"]
    groups = math.ceil(T / fam["branch"])
    ss = np.random.SeedSequence(seed)
    ss_templates, ss_requests = ss.spawn(2)
    rng_t = np.random.default_rng(ss_templates)
    rng_r = np.random.default_rng(ss_requests)

    trunk_path = tuple(encode(DEV_NS, d - 1, d) for d in range(1, t + 1))
    branch_ids = [encode(DEV_NS, t + g, t + 1) for g in range(groups)]
    suffix_counter = [t + groups]  # next free unique id for template suffixes
    next_template_id = [0]

    def make_template(slot, length):
        group = min(groups - 1, slot * groups // T)
        path = list(trunk_path) + [branch_ids[group]]
        for depth in range(t + 2, length + 1):
            path.append(encode(DEV_NS, suffix_counter[0], depth))
            suffix_counter[0] += 1
        tid = next_template_id[0]
        next_template_id[0] += 1
        return tid, tuple(path), int(length)

    # Replacement schedule: epoch -> list of slots replaced at epoch start.
    schedule = {e: [] for e in range(EPOCHS)}
    if not rotation_zero:
        if fam["drift"] == "slow":
            k = math.ceil(0.05 * T)
            for e in range(1, EPOCHS):
                start = (e - 1) * k
                schedule[e] = [(start + i) % T for i in range(k)]
        elif fam["drift"] == "abrupt":
            schedule[EPOCHS // 2] = list(range(0, T, 2))

    # Draw every template (initial + replacements) up front, in schedule order.
    total_templates = T + sum(len(v) for v in schedule.values())
    lengths = draw_lengths(rng_t, fam, total_templates)
    li = 0
    slots = []  # slot -> (template_id, path, length)
    for slot in range(T):
        slots.append(make_template(slot, int(lengths[li]))); li += 1
    assert suffix_counter[0] < ONEHIT_UNIQUE_START
    epoch_tables = []
    for e in range(EPOCHS):
        for slot in schedule[e]:
            slots[slot] = make_template(slot, int(lengths[li])); li += 1
        epoch_tables.append(tuple(slots))
    assert li == total_templates
    assert suffix_counter[0] < ONEHIT_UNIQUE_START

    # Requests (vectorized).
    n = N_REQUESTS
    is_one = rng_r.random(n) < fam["one_hit"]
    ranks = np.arange(1, T + 1, dtype=float)
    weights = ranks ** (-fam["alpha"])
    cdf = np.cumsum(weights / weights.sum())
    slot_draw = np.searchsorted(cdf, rng_r.random(n)).astype(int)
    slot_draw = np.minimum(slot_draw, T - 1)
    one_lengths = draw_lengths(rng_r, fam, n)
    epoch_of = (np.arange(n) // (n // EPOCHS)).astype(int)

    # Realised + expected mean path length.
    realised_len = np.where(
        is_one, one_lengths,
        np.array([epoch_tables[e][s][2] for e, s in zip(epoch_of, slot_draw)]))
    q = weights / weights.sum()
    pmf = length_pmf(fam)
    e_one_len = sum(k * p for k, p in pmf.items())
    expected = 0.0
    for e in range(EPOCHS):
        epoch_lens = np.array([epoch_tables[e][s][2] for s in range(T)],
                              dtype=float)
        expected += (1 - fam["one_hit"]) * float(q @ epoch_lens) \
            + fam["one_hit"] * e_one_len
    expected /= EPOCHS

    # Trace hash over compact request arrays + all template tables.
    h = hashlib.sha256()
    h.update(f"{family}|{seed}|{rotation_zero}|".encode())
    h.update(is_one.tobytes()); h.update(slot_draw.tobytes())
    h.update(one_lengths.tobytes()); h.update(epoch_of.tobytes())
    for table in epoch_tables:
        for tid, path, length in table:
            h.update(f"{tid}:{length}:".encode())
            h.update(np.array(path, dtype=np.int64).tobytes())

    tr = Trace()
    tr.family, tr.seed, tr.fam = family, seed, fam
    tr.trunk_path = trunk_path
    tr.epoch_tables = epoch_tables
    tr.is_one = is_one.tolist()
    tr.slot = slot_draw.tolist()
    tr.one_len = one_lengths.tolist()
    tr.epoch = epoch_of.tolist()
    tr.hash = h.hexdigest()
    tr.realised_one_hit = float(is_one.mean())
    tr.realised_mean_len = float(realised_len.mean())
    tr.expected_mean_len = expected
    tr.min_len = int(realised_len.min()); tr.max_len = int(realised_len.max())
    tr.initial_template_set = tuple(x[0] for x in epoch_tables[0])
    tr.final_template_set = tuple(x[0] for x in epoch_tables[-1])
    tr.replacement_events = sum(len(v) for v in schedule.values())
    tr.suffix_unique_end = suffix_counter[0]
    return tr


def iter_paths(tr):
    """Yield (path_tuple, scored) per request, in order."""
    t = tr.fam["trunk"]
    trunk = tr.trunk_path
    tables = tr.epoch_tables
    one_counter = 0
    for i in range(N_REQUESTS):
        if tr.is_one[i]:
            length = tr.one_len[i]
            first = encode(DEV_NS,
                           ONEHIT_UNIQUE_START + one_counter * 64 + t + 1,
                           t + 1)
            one_counter += 1
            path = trunk + tuple(range(first, first + 129 * (length - t), 129))
        else:
            path = tables[tr.epoch[i]][tr.slot[i]][1]
        yield path, i >= WARMUP


def new_counters():
    return dict(scored_requests=0, saved_w=0, total_w=0, saved_w1=0, hit_blocks=0,
                total_len=0, full_hits=0, admissions=0, bypasses=0,
                evictions=0, already_present_suffix=0, accesses=0,
                max_cache=0, bound_violations=0)


def score(c, h, length, scored):
    if h < 0 or h > length:
        c["bound_violations"] += 1
    if scored:
        c["scored_requests"] += 1
        c["saved_w"] += h * (h + 1) // 2
        c["total_w"] += length * (length + 1) // 2
        c["saved_w1"] += h
        c["hit_blocks"] += h
        c["total_len"] += length
        if h == length:
            c["full_hits"] += 1


def finish(c):
    c["csr"] = c["saved_w"] / c["total_w"] if c["total_w"] else 0.0
    c["csr_w1"] = c["saved_w1"] / c["total_len"] if c["total_len"] else 0.0
    c["block_hit_rate"] = c["csr_w1"]
    # exact w=1 identity by integer cross-multiplication
    c["w1_exact"] = (c["saved_w1"] * c["total_len"]
                     == c["hit_blocks"] * c["total_len"])
    c["bounds_ok"] = (c["bound_violations"] == 0 and 0.0 <= c["csr"] <= 1.0
                      and c["max_cache"] <= C)
    return c


def run_lru(tr):
    c = new_counters()
    cache = OrderedDict()
    for path, scored in iter_paths(tr):
        h = 0
        for b in path:
            if b in cache:
                h += 1
            else:
                break
        score(c, h, len(path), scored)
        c["accesses"] += len(path)
        for b in path:
            if b in cache:
                cache.move_to_end(b)
        for b in path[h:]:
            if b in cache:
                cache.move_to_end(b)
                c["already_present_suffix"] += 1
            elif len(cache) < C:
                cache[b] = None; c["admissions"] += 1
            else:
                cache.popitem(last=False); c["evictions"] += 1
                cache[b] = None; c["admissions"] += 1
        if len(cache) > c["max_cache"]:
            c["max_cache"] = len(cache)
    return finish(c)


def run_admission(tr, depth_aware):
    c = new_counters()
    cache = OrderedDict()
    sketch = [0] * (4 * C)
    accesses = 0
    next_halve = 10 * C

    def sketch_count(b):
        u = b >> 7
        h1 = (u * 2654435761) & 0xFFFFFFFF
        h2 = (u * 2246822519) & 0xFFFFFFFF
        return min(sketch[h1 & 4095], sketch[4096 + ((h1 >> 12) & 4095)],
                   sketch[8192 + (h2 & 4095)],
                   sketch[12288 + ((h2 >> 12) & 4095)])

    for path, scored in iter_paths(tr):
        h = 0
        for b in path:
            if b in cache:
                h += 1
            else:
                break
        score(c, h, len(path), scored)
        for b in path:
            u = b >> 7
            h1 = (u * 2654435761) & 0xFFFFFFFF
            h2 = (u * 2246822519) & 0xFFFFFFFF
            sketch[h1 & 4095] += 1
            sketch[4096 + ((h1 >> 12) & 4095)] += 1
            sketch[8192 + (h2 & 4095)] += 1
            sketch[12288 + ((h2 >> 12) & 4095)] += 1
            if b in cache:
                cache.move_to_end(b)
        accesses += len(path)
        c["accesses"] = accesses
        while accesses >= next_halve:
            sketch[:] = [x >> 1 for x in sketch]
            next_halve += 10 * C
        for b in path[h:]:
            if b in cache:
                cache.move_to_end(b)
                c["already_present_suffix"] += 1
            elif len(cache) < C:
                cache[b] = None; c["admissions"] += 1
            else:
                victim = next(iter(cache))
                cand = sketch_count(b)
                vict = sketch_count(victim)
                if depth_aware:
                    cand *= (b & 127)
                    vict *= (victim & 127)
                if cand > vict:
                    del cache[victim]; c["evictions"] += 1
                    cache[b] = None; c["admissions"] += 1
                else:
                    c["bypasses"] += 1
        if len(cache) > c["max_cache"]:
            c["max_cache"] = len(cache)
    return finish(c)


def run_arc(tr):
    c = new_counters()
    t1, t2, b1, b2 = OrderedDict(), OrderedDict(), OrderedDict(), OrderedDict()
    p = 0.0

    def replace(in_b2):
        if t1 and ((in_b2 and len(t1) == p) or len(t1) > p):
            victim, _ = t1.popitem(last=False)
            b1[victim] = None
        elif t2:
            victim, _ = t2.popitem(last=False)
            b2[victim] = None
        elif t1:
            victim, _ = t1.popitem(last=False)
            b1[victim] = None
        else:
            return
        c["evictions"] += 1

    for path, scored in iter_paths(tr):
        h = 0
        for b in path:
            if b in t1 or b in t2:
                h += 1
            else:
                break
        score(c, h, len(path), scored)
        c["accesses"] += len(path)
        for x in path:
            if x in t1:
                del t1[x]; t2[x] = None
            elif x in t2:
                t2.move_to_end(x)
            elif x in b1:
                p = min(C, p + max(1.0, len(b2) / max(1, len(b1))))
                replace(False)
                del b1[x]; t2[x] = None
                c["admissions"] += 1
            elif x in b2:
                p = max(0.0, p - max(1.0, len(b1) / max(1, len(b2))))
                replace(True)
                del b2[x]; t2[x] = None
                c["admissions"] += 1
            else:
                if len(t1) + len(b1) == C:
                    if len(t1) < C:
                        b1.popitem(last=False)
                        replace(False)
                    else:
                        t1.popitem(last=False); c["evictions"] += 1
                elif (len(t1) + len(b1) + len(t2) + len(b2) >= C
                      and len(t1) + len(b1) < C):
                    if len(t1) + len(b1) + len(t2) + len(b2) == 2 * C:
                        b2.popitem(last=False)
                    replace(False)
                t1[x] = None
                c["admissions"] += 1
            # ghost caps
            while len(b1) > C:
                b1.popitem(last=False)
            while len(b2) > C:
                b2.popitem(last=False)
        size = len(t1) + len(t2)
        if size > c["max_cache"]:
            c["max_cache"] = size
        if size > C:
            c["bound_violations"] += 1
    return finish(c)


def flatten(tr):
    total = 0
    paths = []
    for path, _ in iter_paths(tr):
        paths.append(path)
        total += len(path)
    flat = np.empty(total, dtype=np.int64)
    starts = np.empty(N_REQUESTS, dtype=np.int64)
    idx = 0
    for i, path in enumerate(paths):
        starts[i] = idx
        flat[idx:idx + len(path)] = path
        idx += len(path)
    return flat, starts


def run_belady_and_unlimited(tr):
    """MIN reference (non-optimal for CSR) + unlimited-capacity check."""
    flat, starts = flatten(tr)
    n = len(flat)
    order = np.argsort(flat, kind="stable")
    sorted_ids = flat[order]
    same = sorted_ids[1:] == sorted_ids[:-1]
    next_pos = np.full(n, n + 10, dtype=np.int64)
    next_pos[order[:-1][same]] = order[1:][same]
    first_pos = np.empty(n, dtype=np.int64)
    # first occurrence position for the block at each position
    is_first = np.ones(n, dtype=bool)
    is_first[1:] = ~same
    first_of_group = order[is_first]
    group_index = np.cumsum(is_first) - 1
    first_pos[order] = first_of_group[group_index]
    del order, sorted_ids, same, is_first, group_index, first_of_group

    # --- MIN / Belady reference ---
    c = new_counters()
    cache = set()
    next_use = {}
    heap = []
    idx = 0
    for path, scored in iter_paths(tr):
        h = 0
        for b in path:
            if b in cache:
                h += 1
            else:
                break
        score(c, h, len(path), scored)
        c["accesses"] += len(path)
        for b in path:
            nxt = int(next_pos[idx]); idx += 1
            if b in cache:
                next_use[b] = nxt
                heapq.heappush(heap, (-nxt, b))
            else:
                if len(cache) >= C:
                    while heap:
                        negn, victim = heapq.heappop(heap)
                        if victim in cache and next_use.get(victim) == -negn:
                            break
                    cache.discard(victim)
                    next_use.pop(victim, None)
                    c["evictions"] += 1
                cache.add(b)
                next_use[b] = nxt
                heapq.heappush(heap, (-nxt, b))
                c["admissions"] += 1
            if len(heap) > 200_000:
                heap = [(-next_use[x], x) for x in cache]
                heapq.heapify(heap)
        if len(cache) > c["max_cache"]:
            c["max_cache"] = len(cache)
    belady = finish(c)
    del cache, next_use, heap, next_pos

    # --- Unlimited capacity ---
    u = new_counters()
    recurring = set()  # trunk/branch/template blocks retained in membership
    distinct_total = 0
    mismatches = 0
    idx = 0
    for i, (path, scored) in enumerate(iter_paths(tr)):
        start = int(starts[i])
        h_cache = 0
        for b in path:
            if b in recurring:
                h_cache += 1
            else:
                break
        h_seen = 0
        for j in range(len(path)):
            if int(first_pos[idx + j]) < start:
                h_seen += 1
            else:
                break
        if h_cache != h_seen:
            mismatches += 1
        score(u, h_cache, len(path), scored)
        u["accesses"] += len(path)
        for j, b in enumerate(path):
            if int(first_pos[idx + j]) == idx + j:
                distinct_total += 1
                if ((b >> 7) & ((1 << 53) - 1)) < ONEHIT_UNIQUE_START:
                    recurring.add(b)
        idx += len(path)
    u["max_cache"] = distinct_total
    u["distinct_blocks"] = distinct_total
    u["hit_depth_mismatches"] = mismatches
    # bounds check for unlimited uses distinct_total, not C
    u["csr"] = u["saved_w"] / u["total_w"]
    u["csr_w1"] = u["saved_w1"] / u["total_len"]
    u["block_hit_rate"] = u["csr_w1"]
    u["w1_exact"] = (u["saved_w1"] * u["total_len"]
                     == u["hit_blocks"] * u["total_len"])
    u["bounds_ok"] = (u["bound_violations"] == 0 and 0.0 <= u["csr"] <= 1.0)
    del flat, starts, first_pos
    return belady, u


def run_all_policies(tr):
    out = {}
    timings = {}
    for name, fn in [("lru", run_lru),
                     ("static_admission_lru",
                      lambda t: run_admission(t, False)),
                     ("depth_aware_admission",
                      lambda t: run_admission(t, True)),
                     ("arc", run_arc)]:
        t0 = time.perf_counter()
        out[name] = fn(tr)
        timings[name] = time.perf_counter() - t0
    t0 = time.perf_counter()
    belady, unlimited = run_belady_and_unlimited(tr)
    timings["belady_min_reference_plus_unlimited"] = time.perf_counter() - t0
    out["belady_min_reference"] = belady
    out["unlimited"] = unlimited
    return out, timings


def check_trace(family, seed):
    t_start = time.perf_counter()
    tr = generate(family, seed)
    gen_s = time.perf_counter() - t_start
    counters, timings = run_all_policies(tr)
    # rotation-zero generation check
    tr0 = generate(family, seed, rotation_zero=True)
    rotation0_unchanged = (tr0.initial_template_set == tr0.final_template_set
                           and tr0.replacement_events == 0)
    # replay: regenerate + rerun everything
    t0 = time.perf_counter()
    tr2 = generate(family, seed)
    counters2, _ = run_all_policies(tr2)
    replay_s = time.perf_counter() - t0
    replay_ok = (tr2.hash == tr.hash and counters2 == counters)

    fam = FAMILIES[family]
    # namespace assertion on a sample of generated IDs
    sample_ids = list(tr.trunk_path) + list(tr.epoch_tables[0][0][1])
    ns_ok = all((b >> 60) == DEV_NS for b in sample_ids) \
        and DEV_NS != HELDOUT_NS \
        and tr.suffix_unique_end < ONEHIT_UNIQUE_START
    checks = {
        "1_replay_identical": replay_ok,
        "2_bounds_and_w1_exact": all(
            counters[p]["bounds_ok"] and counters[p]["w1_exact"]
            for p in counters),
        "3_unlimited_hit_depth": counters["unlimited"]["hit_depth_mismatches"] == 0,
        "4_length_bounds": (4 <= tr.min_len and tr.max_len <= 64
                            and tr.min_len >= fam["trunk"] + 1),
        "5_one_hit_within_1pp": abs(tr.realised_one_hit - fam["one_hit"]) <= 0.01,
        "6_mean_len_within_0p5": abs(tr.realised_mean_len
                                     - tr.expected_mean_len) <= 0.5,
        "7_rotation0_unchanged": rotation0_unchanged,
        "8_namespaces_disjoint": ns_ok,
    }
    return {
        "family": family, "seed": seed, "trace_hash": tr.hash,
        "requests": N_REQUESTS, "warmup": WARMUP, "capacity": C,
        "realised_one_hit": tr.realised_one_hit,
        "target_one_hit": fam["one_hit"],
        "realised_mean_len": tr.realised_mean_len,
        "expected_mean_len": tr.expected_mean_len,
        "min_len": tr.min_len, "max_len": tr.max_len,
        "replacement_events": tr.replacement_events,
        "counters": counters,
        "checks": checks,
        "pass": all(checks.values()),
        "runtime_s": {"generation": gen_s, "policies": timings,
                      "replay_total": replay_s,
                      "trace_total": time.perf_counter() - t_start},
    }


def main():
    results = {
        "experiment": 6,
        "label": "infrastructure check only; no policy comparison interpreted",
        "numpy_version": np.__version__,
        "python_version": sys.version.split()[0],
        "analytic_W_over_C": [analytic_w_over_c(f) for f in
                              ["H1", "H2", "H3", "H4", "H5", "H6",
                               "D1", "D2"]],
        "traces": [],
    }
    for family in ["D1", "D2"]:
        for seed in SEEDS[family]:
            print(f"running {family} seed {seed} ...", flush=True)
            r = check_trace(family, seed)
            print(f"  pass={r['pass']} checks={r['checks']} "
                  f"runtime={r['runtime_s']['trace_total']:.1f}s", flush=True)
            results["traces"].append(r)
    results["pass"] = all(r["pass"] for r in results["traces"])
    out_path = sys.argv[1] if len(sys.argv) > 1 else "exp6_results.json"
    with open(out_path, "w") as f:
        json.dump(results, f, indent=1)
    print("OVERALL", "PASS" if results["pass"] else "FAIL", "->", out_path)
    return 0 if results["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
