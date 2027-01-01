#!/usr/bin/env python3
"""Experiment 8 (hypothesis 6b): E1 simulator correctness for slow drift,
LogNormal path lengths and the replacement count-min sketch.

Development family D3 only, plus D1/D2/D3 small-stream equivalence checks
and a D2 old-sketch shadow report. No held-out trace is generated, no
policy-difference estimand is computed, and no CSR comparison is made.
Protocol: EXP6B_PROTOCOL.md in this directory (committed before the run).
Metric definitions: E1_METRIC_SPEC.md. Policies: E1_BASELINE_VALIDATION.md
with the sketch hash replaced as specified in the protocol.

Usage:
  python3 exp6b_generator_simulator.py --analytic-only
  python3 exp6b_generator_simulator.py --smoke   (tiny synthetic only)
  python3 exp6b_generator_simulator.py exp6b_results.json
"""
import hashlib
import heapq
import json
import math
import sys
import time
from array import array
from collections import Counter, OrderedDict

import numpy as np

C = 4096
N_REQUESTS = 200_000
WARMUP = 20_000
EPOCHS = 20
DEV_NS = 1
HELDOUT_NS = 2  # reserved; no held-out ID is generated here
ONEHIT_UNIQUE_START = 10_000_000
SEEDS = {"D3": [3101, 3102]}
SMALL_STREAMS = [("D1", 1101), ("D2", 2101), ("D3", 3101)]
SMALL_REQUESTS = 2000
SMALL_CAPACITIES = [16, 64]
SKETCH_ID_COUNT = 65_536

# trunk, branching_mean, alpha, path_dist, one_hit, drift, templates.
# D1/D2 are the Experiment 6 development families, unchanged. D3 is new.
# Held-out families are not defined here at all: nothing in this script
# can generate a held-out trace.
FAMILIES = {
    "D1": dict(trunk=1, branch=1.5, alpha=0.4, dist=("normal", 10, 3),
               one_hit=0.05, drift="none", templates=256),
    "D2": dict(trunk=10, branch=16.0, alpha=1.6, dist=("normal", 52, 6),
               one_hit=0.75, drift="abrupt", templates=192),
    "D3": dict(trunk=9, branch=14.0, alpha=0.5,
               dist=("lognormal", 3.7, 0.3), one_hit=0.65,
               drift="slow_formula", templates=208),
}

# Replacement sketch: 4 rows, separately seeded 64-bit mixing hashes.
# Seeds/multipliers are arbitrary fixed constants chosen a priori for
# this protocol; they were not fit to any trace.
MASK64 = (1 << 64) - 1
SKETCH_SEEDS = (0x9E3779B97F4A7C15, 0xC2B2AE3D27D4EB4F,
                0x165667B19E3779F9, 0x85EBCA77C2B2AE63)
SKETCH_MULT_1 = 0xBF58476D1CE4E5B9
SKETCH_MULT_2 = 0x94D049BB133111EB

# Prefix sums of the weight tables w_d = d (primary) and w_d = 1.
W_PREFIX = [d * (d + 1) // 2 for d in range(65)]
W1_PREFIX = list(range(65))


def encode(ns, unique, depth):
    return (ns << 60) | (unique << 7) | depth


def unique_of(block):
    return (block >> 7) & ((1 << 53) - 1)


def depth_of(block):
    return block & 127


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


def analytic_w_over_c(family, fam=None):
    fam = fam or FAMILIES[family]
    t, T = fam["trunk"], fam["templates"]
    groups = math.ceil(T / fam["branch"])
    pmf = length_pmf(fam)
    e_len = sum(k * p for k, p in pmf.items())
    e_suffix = sum(max(k - t - 1, 0) * p for k, p in pmf.items())
    w = t + groups + T * e_suffix
    return dict(family=family, trunk=t, templates=T, branch_groups=groups,
                expected_length=e_len, analytic_W=w, W_over_C=w / C)


def draw_lengths(rng, fam, count):
    kind, a, b = fam["dist"]
    if kind == "normal":
        raw = rng.normal(a, b, size=count)
    else:
        raw = rng.lognormal(a, b, size=count)
    lo = max(4, fam["trunk"] + 1)
    return np.clip(np.rint(raw), lo, 64).astype(int)


def drift_schedule(fam, rotation_zero=False):
    """Epoch index (0..19) -> sorted list of template slots replaced at
    the start of that epoch.

    slow_formula (D3): epochs e = 2..19 replace every slot s with
    s % 20 == (7 * (e - 2) + 3) % 20. Epochs 0 and 1 (the warm-up
    epochs) replace nothing. Residues are distinct over e = 2..19
    because 7 is coprime to 20, so no slot is replaced twice.
    """
    T = fam["templates"]
    schedule = {e: [] for e in range(EPOCHS)}
    if rotation_zero:
        return schedule
    if fam["drift"] == "slow_formula":
        for e in range(2, EPOCHS):
            residue = (7 * (e - 2) + 3) % 20
            schedule[e] = [s for s in range(T) if s % 20 == residue]
    elif fam["drift"] == "slow":  # Experiment 6 schedule; not run here
        k = math.ceil(0.05 * T)
        for e in range(1, EPOCHS):
            start = (e - 1) * k
            schedule[e] = [(start + i) % T for i in range(k)]
    elif fam["drift"] == "abrupt":
        schedule[EPOCHS // 2] = list(range(0, T, 2))
    elif fam["drift"] != "none":
        raise ValueError(f"unknown drift {fam['drift']!r}")
    return schedule


class Trace:
    pass


def generate(family, seed, rotation_zero=False, fam=None,
             n_requests=N_REQUESTS, warmup=WARMUP):
    fam = fam or FAMILIES[family]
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

    schedule = drift_schedule(fam, rotation_zero=rotation_zero)

    # Draw every template (initial + replacements) up front, in schedule
    # order: epoch ascending, slot ascending within an epoch.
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

    # Requests (vectorized), same draw order as Experiment 6.
    n = n_requests
    is_one = rng_r.random(n) < fam["one_hit"]
    ranks = np.arange(1, T + 1, dtype=float)
    weights = ranks ** (-fam["alpha"])
    cdf = np.cumsum(weights / weights.sum())
    slot_draw = np.searchsorted(cdf, rng_r.random(n)).astype(int)
    slot_draw = np.minimum(slot_draw, T - 1)
    one_lengths = draw_lengths(rng_r, fam, n)
    epoch_of = (np.arange(n) // (n // EPOCHS)).astype(int)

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

    h = hashlib.sha256()
    h.update(f"{family}|{seed}|{rotation_zero}|{n}|".encode())
    h.update(is_one.tobytes()); h.update(slot_draw.tobytes())
    h.update(one_lengths.tobytes()); h.update(epoch_of.tobytes())
    for table in epoch_tables:
        for tid, path, length in table:
            h.update(f"{tid}:{length}:".encode())
            h.update(np.array(path, dtype=np.int64).tobytes())

    tr = Trace()
    tr.family, tr.seed, tr.fam = family, seed, fam
    tr.n_requests, tr.warmup = n, warmup
    tr.trunk_path = trunk_path
    tr.branch_groups = groups
    tr.schedule = schedule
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
    for i in range(tr.n_requests):
        if tr.is_one[i]:
            length = tr.one_len[i]
            first = encode(DEV_NS,
                           ONEHIT_UNIQUE_START + one_counter * 64 + t + 1,
                           t + 1)
            one_counter += 1
            path = trunk + tuple(range(first, first + 129 * (length - t), 129))
        else:
            path = tables[tr.epoch[i]][tr.slot[i]][1]
        yield path, i >= tr.warmup


# ---------------------------------------------------------------- counters

def new_counters():
    return dict(scored_requests=0, saved_w=0, total_w=0, saved_w1_general=0,
                hit_blocks=0, total_len=0, full_hits=0, admissions=0,
                bypasses=0, evictions=0, already_present_suffix=0,
                accesses=0, max_cache=0, bound_violations=0)


def score(c, h, length, scored):
    if h < 0 or h > length:
        c["bound_violations"] += 1
    if scored:
        c["scored_requests"] += 1
        c["saved_w"] += W_PREFIX[h]
        c["total_w"] += W_PREFIX[length]
        # General-weight accumulator for w_d = 1 (prefix-sum table),
        # accumulated separately from the hit-block count below.
        c["saved_w1_general"] += W1_PREFIX[h]
        c["hit_blocks"] += h
        c["total_len"] += length
        if h == length:
            c["full_hits"] += 1


def finish(c, capacity):
    c["csr"] = c["saved_w"] / c["total_w"] if c["total_w"] else 0.0
    c["block_hit_rate"] = (c["hit_blocks"] / c["total_len"]
                           if c["total_len"] else 0.0)
    c["w1_general_equals_hit"] = (c["saved_w1_general"] == c["hit_blocks"])
    c["bounds_ok"] = (c["bound_violations"] == 0
                      and 0.0 <= c["csr"] <= 1.0
                      and (capacity is None or c["max_cache"] <= capacity))
    return c


def hit_depth(path, cache_set):
    h = 0
    for b in path:
        if b in cache_set:
            h += 1
        else:
            break
    return h


# ------------------------------------------------------------------- sketch

def sketch_buckets(block, width):
    """4 separately seeded 64-bit mixing hashes -> one bucket per row.

    width must be a power of two; the bucket is the top log2(width)
    bits of the mixed 64-bit value, so every input bit (namespace,
    unique field including values above 2^24, depth) can affect it.
    """
    shift = 64 - (width.bit_length() - 1)
    out = []
    for seed in SKETCH_SEEDS:
        z = (block ^ seed) & MASK64
        z = (z * SKETCH_MULT_1) & MASK64
        z ^= z >> 29
        z = (z * SKETCH_MULT_2) & MASK64
        z ^= z >> 32
        out.append(z >> shift)
    return tuple(out)


def old_sketch_buckets(block, width):
    """Experiment 6 sketch hash, kept only for the D2 shadow report.

    At width 4096 this is exactly the Experiment 6 hash. Smaller
    power-of-two widths (smoke test only) keep the top bits of each
    12-bit slice."""
    assert width <= 4096 and width & (width - 1) == 0
    keep = 12 - (width.bit_length() - 1)
    u = block >> 7
    h1 = (u * 2654435761) & 0xFFFFFFFF
    h2 = (u * 2246822519) & 0xFFFFFFFF
    return ((h1 & 4095) >> keep, ((h1 >> 12) & 4095) >> keep,
            (h2 & 4095) >> keep, ((h2 >> 12) & 4095) >> keep)


# ------------------------------------------------------------- orphan share

def build_parent_map(tr):
    """Parent of every recurring block (trunk, branch, template suffix
    in any epoch table). One-hit parents are derived in orphan_share."""
    parent = {}
    trunk = tr.trunk_path
    for i, b in enumerate(trunk):
        parent[b] = trunk[i - 1] if i else None
    for table in tr.epoch_tables:
        for _tid, path, _length in table:
            for i in range(len(trunk), len(path)):
                parent[path[i]] = path[i - 1]
    return parent


def orphan_share(cache_set, parent_map, trunk_path):
    """Share of cached blocks whose parent block is not cached.
    Report only; no threshold is applied anywhere."""
    if not cache_set:
        return 0.0
    t = len(trunk_path)
    orphans = 0
    for b in cache_set:
        d = depth_of(b)
        if d <= 1:
            continue
        if b in parent_map:
            parent = parent_map[b]
        elif d == t + 1:  # one-hit first suffix block
            parent = trunk_path[-1]
        else:  # one-hit suffix: unique ids are consecutive along a path
            parent = encode(DEV_NS, unique_of(b) - 1, d - 1)
        if parent not in cache_set:
            orphans += 1
    return orphans / len(cache_set)


def orphan_summary(snapshots):
    if not snapshots:
        return None
    return dict(snapshots=snapshots, mean=sum(snapshots) / len(snapshots),
                final=snapshots[-1], minimum=min(snapshots),
                maximum=max(snapshots))


# ----------------------------------------------------------------- policies
# Each primary policy takes an iterable of (path, scored) and a capacity,
# so the full-trace run and the 2000-request equivalence check execute
# exactly the same code.

def run_lru(paths, capacity, record=False, snapshot_every=None,
            parent_map=None, trunk_path=None):
    c = new_counters()
    cache = OrderedDict()
    hit_depths = [] if record else None
    snapshots = [] if snapshot_every else None
    for i, (path, scored) in enumerate(paths):
        h = hit_depth(path, cache)
        if record:
            hit_depths.append(h)
        score(c, h, len(path), scored)
        c["accesses"] += len(path)
        for b in path:
            if b in cache:
                cache.move_to_end(b)
        for b in path[h:]:
            if b in cache:
                cache.move_to_end(b)
                c["already_present_suffix"] += 1
            elif len(cache) < capacity:
                cache[b] = None; c["admissions"] += 1
            else:
                cache.popitem(last=False); c["evictions"] += 1
                cache[b] = None; c["admissions"] += 1
        if len(cache) > c["max_cache"]:
            c["max_cache"] = len(cache)
        if snapshot_every and (i + 1) % snapshot_every == 0:
            snapshots.append(orphan_share(set(cache), parent_map, trunk_path))
    return dict(counters=finish(c, capacity), hit_depths=hit_depths,
                orphan=orphan_summary(snapshots) if snapshots else None)


def run_admission(paths, capacity, depth_aware, record=False,
                  snapshot_every=None, parent_map=None, trunk_path=None,
                  shadow_old=False):
    """Admission-LRU with the replacement sketch. With shadow_old, the
    Experiment 6 sketch is updated in parallel on the same access
    stream and its would-be decision is recorded at every admission
    decision; it never affects the cache. Static scoring only."""
    assert not (shadow_old and depth_aware)
    c = new_counters()
    cache = OrderedDict()
    width = capacity
    sketch = [[0] * width for _ in range(4)]
    old_sketch = [[0] * width for _ in range(4)] if shadow_old else None
    accesses = 0
    next_halve = 10 * capacity
    bucket_cache = {}       # recurring block -> new-sketch buckets
    old_bucket_cache = {}   # recurring block -> old-sketch buckets
    victim_cached = [None, None, None]  # victim id, new buckets, old buckets
    hit_depths = [] if record else None
    snapshots = [] if snapshot_every else None
    decisions = dict(decisions=0, new_admit=0, new_bypass=0,
                     old_would_admit=0, old_would_bypass=0, differ=0,
                     new_admit_old_bypass=0, new_bypass_old_admit=0) \
        if shadow_old else None

    def buckets_for(b):
        if unique_of(b) < ONEHIT_UNIQUE_START:
            got = bucket_cache.get(b)
            if got is None:
                got = sketch_buckets(b, width)
                bucket_cache[b] = got
            return got
        return sketch_buckets(b, width)

    def old_buckets_for(b):
        if unique_of(b) < ONEHIT_UNIQUE_START:
            got = old_bucket_cache.get(b)
            if got is None:
                got = old_sketch_buckets(b, width)
                old_bucket_cache[b] = got
            return got
        return old_sketch_buckets(b, width)

    for i, (path, scored) in enumerate(paths):
        h = hit_depth(path, cache)
        if record:
            hit_depths.append(h)
        score(c, h, len(path), scored)
        path_buckets = []
        path_old_buckets = [] if shadow_old else None
        s0, s1, s2, s3 = sketch
        for b in path:
            bk = buckets_for(b)
            path_buckets.append(bk)
            s0[bk[0]] += 1; s1[bk[1]] += 1; s2[bk[2]] += 1; s3[bk[3]] += 1
            if shadow_old:
                ob = old_buckets_for(b)
                path_old_buckets.append(ob)
                o0, o1, o2, o3 = old_sketch
                o0[ob[0]] += 1; o1[ob[1]] += 1
                o2[ob[2]] += 1; o3[ob[3]] += 1
            if b in cache:
                cache.move_to_end(b)
        accesses += len(path)
        c["accesses"] = accesses
        while accesses >= next_halve:
            sketch[:] = [[x >> 1 for x in row] for row in sketch]
            if shadow_old:
                old_sketch[:] = [[x >> 1 for x in row] for row in old_sketch]
            next_halve += 10 * capacity
        s0, s1, s2, s3 = sketch
        for j in range(h, len(path)):
            b = path[j]
            if b in cache:
                cache.move_to_end(b)
                c["already_present_suffix"] += 1
            elif len(cache) < capacity:
                cache[b] = None; c["admissions"] += 1
            else:
                victim = next(iter(cache))
                if victim_cached[0] != victim:
                    victim_cached[0] = victim
                    victim_cached[1] = buckets_for(victim)
                    victim_cached[2] = (old_buckets_for(victim)
                                        if shadow_old else None)
                bk = path_buckets[j]
                cand = min(s0[bk[0]], s1[bk[1]], s2[bk[2]], s3[bk[3]])
                vb = victim_cached[1]
                vict = min(s0[vb[0]], s1[vb[1]], s2[vb[2]], s3[vb[3]])
                if depth_aware:
                    cand *= depth_of(b)
                    vict *= depth_of(victim)
                admit = cand > vict
                if shadow_old:
                    o0, o1, o2, o3 = old_sketch
                    ob = path_old_buckets[j]
                    old_cand = min(o0[ob[0]], o1[ob[1]],
                                   o2[ob[2]], o3[ob[3]])
                    ovb = victim_cached[2]
                    old_vict = min(o0[ovb[0]], o1[ovb[1]],
                                   o2[ovb[2]], o3[ovb[3]])
                    old_admit = old_cand > old_vict
                    decisions["decisions"] += 1
                    decisions["new_admit" if admit else "new_bypass"] += 1
                    decisions["old_would_admit" if old_admit
                              else "old_would_bypass"] += 1
                    if admit != old_admit:
                        decisions["differ"] += 1
                        decisions["new_admit_old_bypass" if admit
                                  else "new_bypass_old_admit"] += 1
                if admit:
                    del cache[victim]; c["evictions"] += 1
                    cache[b] = None; c["admissions"] += 1
                else:
                    c["bypasses"] += 1
        if len(cache) > c["max_cache"]:
            c["max_cache"] = len(cache)
        if snapshot_every and (i + 1) % snapshot_every == 0:
            snapshots.append(orphan_share(set(cache), parent_map, trunk_path))
    if decisions is not None:
        decisions["differ_share"] = (decisions["differ"] / decisions["decisions"]
                                     if decisions["decisions"] else 0.0)
    return dict(counters=finish(c, capacity), hit_depths=hit_depths,
                orphan=orphan_summary(snapshots) if snapshots else None,
                shadow_decisions=decisions)


def run_arc(paths, capacity, record=False, snapshot_every=None,
            parent_map=None, trunk_path=None):
    c = new_counters()
    t1, t2, b1, b2 = OrderedDict(), OrderedDict(), OrderedDict(), OrderedDict()
    p = 0.0
    hit_depths = [] if record else None
    snapshots = [] if snapshot_every else None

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

    for i, (path, scored) in enumerate(paths):
        h = 0
        for b in path:
            if b in t1 or b in t2:
                h += 1
            else:
                break
        if record:
            hit_depths.append(h)
        score(c, h, len(path), scored)
        c["accesses"] += len(path)
        for x in path:
            if x in t1:
                del t1[x]; t2[x] = None
            elif x in t2:
                t2.move_to_end(x)
            elif x in b1:
                p = min(capacity, p + max(1.0, len(b2) / max(1, len(b1))))
                replace(False)
                del b1[x]; t2[x] = None
                c["admissions"] += 1
            elif x in b2:
                p = max(0.0, p - max(1.0, len(b1) / max(1, len(b2))))
                replace(True)
                del b2[x]; t2[x] = None
                c["admissions"] += 1
            else:
                if len(t1) + len(b1) == capacity:
                    if len(t1) < capacity:
                        b1.popitem(last=False)
                        replace(False)
                    else:
                        t1.popitem(last=False); c["evictions"] += 1
                elif (len(t1) + len(b1) + len(t2) + len(b2) >= capacity
                      and len(t1) + len(b1) < capacity):
                    if len(t1) + len(b1) + len(t2) + len(b2) == 2 * capacity:
                        b2.popitem(last=False)
                    replace(False)
                t1[x] = None
                c["admissions"] += 1
            while len(b1) > capacity:
                b1.popitem(last=False)
            while len(b2) > capacity:
                b2.popitem(last=False)
        size = len(t1) + len(t2)
        if size > c["max_cache"]:
            c["max_cache"] = size
        if size > capacity:
            c["bound_violations"] += 1
        if snapshot_every and (i + 1) % snapshot_every == 0:
            snapshots.append(orphan_share(set(t1) | set(t2),
                                          parent_map, trunk_path))
    return dict(counters=finish(c, capacity), hit_depths=hit_depths,
                orphan=orphan_summary(snapshots) if snapshots else None)


def flatten(tr):
    total = 0
    paths = []
    for path, _ in iter_paths(tr):
        paths.append(path)
        total += len(path)
    flat = np.empty(total, dtype=np.int64)
    starts = np.empty(tr.n_requests, dtype=np.int64)
    idx = 0
    for i, path in enumerate(paths):
        starts[i] = idx
        flat[idx:idx + len(path)] = path
        idx += len(path)
    return flat, starts


def run_belady_and_unlimited(tr, capacity=C, snapshot_every=None,
                             parent_map=None):
    """MIN reference (non-optimal for CSR) + unlimited-capacity check,
    as in Experiment 6."""
    flat, starts = flatten(tr)
    n = len(flat)
    order = np.argsort(flat, kind="stable")
    sorted_ids = flat[order]
    same = sorted_ids[1:] == sorted_ids[:-1]
    next_pos = np.full(n, n + 10, dtype=np.int64)
    next_pos[order[:-1][same]] = order[1:][same]
    first_pos = np.empty(n, dtype=np.int64)
    is_first = np.ones(n, dtype=bool)
    is_first[1:] = ~same
    first_of_group = order[is_first]
    group_index = np.cumsum(is_first) - 1
    first_pos[order] = first_of_group[group_index]
    del order, sorted_ids, same, is_first, group_index, first_of_group

    c = new_counters()
    cache = set()
    next_use = {}
    heap = []
    snapshots = [] if snapshot_every else None
    idx = 0
    for i, (path, scored) in enumerate(iter_paths(tr)):
        h = hit_depth(path, cache)
        score(c, h, len(path), scored)
        c["accesses"] += len(path)
        for b in path:
            nxt = int(next_pos[idx]); idx += 1
            if b in cache:
                next_use[b] = nxt
                heapq.heappush(heap, (-nxt, b))
            else:
                if len(cache) >= capacity:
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
        if snapshot_every and (i + 1) % snapshot_every == 0:
            snapshots.append(orphan_share(set(cache), parent_map,
                                          tr.trunk_path))
    belady = finish(c, capacity)
    belady_orphan = orphan_summary(snapshots) if snapshots else None
    del cache, next_use, heap, next_pos

    u = new_counters()
    recurring = set()
    distinct_total = 0
    mismatches = 0
    idx = 0
    for i, (path, scored) in enumerate(iter_paths(tr)):
        start = int(starts[i])
        h_cache = hit_depth(path, recurring)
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
                if unique_of(b) < ONEHIT_UNIQUE_START:
                    recurring.add(b)
        idx += len(path)
    u["max_cache"] = distinct_total
    u["distinct_blocks"] = distinct_total
    u["hit_depth_mismatches"] = mismatches
    unlimited = finish(u, None)
    del flat, starts, first_pos
    return belady, belady_orphan, unlimited


def run_all_policies(tr, with_orphan=False):
    parent_map = build_parent_map(tr) if with_orphan else None
    snap = (tr.n_requests // EPOCHS) if with_orphan else None
    kw = dict(snapshot_every=snap, parent_map=parent_map,
              trunk_path=tr.trunk_path)
    out, orphan, timings = {}, {}, {}
    for name, fn in [("lru", lambda: run_lru(iter_paths(tr), C, **kw)),
                     ("static_admission_lru",
                      lambda: run_admission(iter_paths(tr), C, False, **kw)),
                     ("depth_aware_admission",
                      lambda: run_admission(iter_paths(tr), C, True, **kw)),
                     ("arc", lambda: run_arc(iter_paths(tr), C, **kw))]:
        t0 = time.perf_counter()
        r = fn()
        timings[name] = time.perf_counter() - t0
        out[name] = r["counters"]
        if with_orphan:
            orphan[name] = r["orphan"]
    t0 = time.perf_counter()
    belady, belady_orphan, unlimited = run_belady_and_unlimited(
        tr, C, snapshot_every=snap, parent_map=parent_map)
    timings["belady_min_reference_plus_unlimited"] = time.perf_counter() - t0
    out["belady_min_reference"] = belady
    out["unlimited"] = unlimited
    if with_orphan:
        orphan["belady_min_reference"] = belady_orphan
    return out, orphan, timings


# ------------------------------------------- separate simple implementations
# Naive list-based re-implementations for check 5. They share only the
# protocol constants (hash seeds/multipliers, halving rule) with the
# primary code; cache and sketch logic are written independently.

def simple_buckets(block, width):
    shift = 64 - (width.bit_length() - 1)
    result = []
    for seed in SKETCH_SEEDS:
        z = (block ^ seed) % (1 << 64)
        z = (z * SKETCH_MULT_1) % (1 << 64)
        z = z ^ (z // (1 << 29))
        z = (z * SKETCH_MULT_2) % (1 << 64)
        z = z ^ (z // (1 << 32))
        result.append(z // (1 << shift))
    return result


def simple_run(paths, capacity, policy):
    """paths: list of path tuples, all scored. Returns (counters,
    hit_depths) with the same counter fields as the primary code."""
    c = new_counters()
    hit_depths = []
    cache = []  # LRU first, MRU last; for ARC this is unused
    t1, t2, b1, b2 = [], [], [], []
    p = 0.0
    sketch = [[0] * capacity for _ in range(4)]
    accesses = 0
    next_halve = 10 * capacity

    def move_to_mru(lst, x):
        lst.remove(x)
        lst.append(x)

    def arc_replace(in_b2):
        nonlocal p
        if t1 and ((in_b2 and len(t1) == p) or len(t1) > p):
            b1.append(t1.pop(0))
        elif t2:
            b2.append(t2.pop(0))
        elif t1:
            b1.append(t1.pop(0))
        else:
            return
        c["evictions"] += 1

    for path in paths:
        if policy == "arc":
            h = 0
            for b in path:
                if b in t1 or b in t2:
                    h += 1
                else:
                    break
        else:
            h = 0
            for b in path:
                if b in cache:
                    h += 1
                else:
                    break
        hit_depths.append(h)
        score(c, h, len(path), True)
        c["accesses"] += len(path)

        if policy == "lru":
            for b in path:
                if b in cache:
                    move_to_mru(cache, b)
            for b in path[h:]:
                if b in cache:
                    move_to_mru(cache, b)
                    c["already_present_suffix"] += 1
                elif len(cache) < capacity:
                    cache.append(b); c["admissions"] += 1
                else:
                    cache.pop(0); c["evictions"] += 1
                    cache.append(b); c["admissions"] += 1
            size = len(cache)
        elif policy in ("static_admission_lru", "depth_aware_admission"):
            depth_aware = policy == "depth_aware_admission"
            for b in path:
                bk = simple_buckets(b, capacity)
                for row in range(4):
                    sketch[row][bk[row]] += 1
                if b in cache:
                    move_to_mru(cache, b)
            accesses += len(path)
            while accesses >= next_halve:
                sketch = [[x // 2 for x in row] for row in sketch]
                next_halve += 10 * capacity
            for b in path[h:]:
                if b in cache:
                    move_to_mru(cache, b)
                    c["already_present_suffix"] += 1
                elif len(cache) < capacity:
                    cache.append(b); c["admissions"] += 1
                else:
                    victim = cache[0]
                    cb = simple_buckets(b, capacity)
                    vb = simple_buckets(victim, capacity)
                    cand = min(sketch[r][cb[r]] for r in range(4))
                    vict = min(sketch[r][vb[r]] for r in range(4))
                    if depth_aware:
                        cand *= depth_of(b)
                        vict *= depth_of(victim)
                    if cand > vict:
                        cache.pop(0); c["evictions"] += 1
                        cache.append(b); c["admissions"] += 1
                    else:
                        c["bypasses"] += 1
            size = len(cache)
        elif policy == "arc":
            for x in path:
                if x in t1:
                    t1.remove(x); t2.append(x)
                elif x in t2:
                    move_to_mru(t2, x)
                elif x in b1:
                    p = min(capacity, p + max(1.0, len(b2) / max(1, len(b1))))
                    arc_replace(False)
                    b1.remove(x); t2.append(x)
                    c["admissions"] += 1
                elif x in b2:
                    p = max(0.0, p - max(1.0, len(b1) / max(1, len(b2))))
                    arc_replace(True)
                    b2.remove(x); t2.append(x)
                    c["admissions"] += 1
                else:
                    if len(t1) + len(b1) == capacity:
                        if len(t1) < capacity:
                            b1.pop(0)
                            arc_replace(False)
                        else:
                            t1.pop(0); c["evictions"] += 1
                    elif (len(t1) + len(b1) + len(t2) + len(b2) >= capacity
                          and len(t1) + len(b1) < capacity):
                        if len(t1) + len(b1) + len(t2) + len(b2) == 2 * capacity:
                            b2.pop(0)
                        arc_replace(False)
                    t1.append(x)
                    c["admissions"] += 1
                while len(b1) > capacity:
                    b1.pop(0)
                while len(b2) > capacity:
                    b2.pop(0)
            size = len(t1) + len(t2)
            if size > capacity:
                c["bound_violations"] += 1
        else:
            raise ValueError(policy)
        if size > c["max_cache"]:
            c["max_cache"] = size
    return finish(c, capacity), hit_depths


def primary_small_run(paths, capacity, policy):
    scored = [(p, True) for p in paths]
    if policy == "lru":
        r = run_lru(iter(scored), capacity, record=True)
    elif policy == "static_admission_lru":
        r = run_admission(iter(scored), capacity, False, record=True)
    elif policy == "depth_aware_admission":
        r = run_admission(iter(scored), capacity, True, record=True)
    elif policy == "arc":
        r = run_arc(iter(scored), capacity, record=True)
    else:
        raise ValueError(policy)
    return r["counters"], r["hit_depths"]


# -------------------------------------------------------------------- checks

def check_drift(tr):
    """Check 2: replaced-slot formula, no repeat, only suffix+length
    change, branch groups stay."""
    fam, t, T = tr.fam, tr.fam["trunk"], tr.fam["templates"]
    expected = drift_schedule(fam)
    formula_ok = True
    replaced_all = []
    epoch_detail = []
    for e in range(1, EPOCHS):
        changed = [s for s in range(T)
                   if tr.epoch_tables[e][s][0] != tr.epoch_tables[e - 1][s][0]]
        ok = changed == expected[e]
        formula_ok = formula_ok and ok
        replaced_all.extend(changed)
        epoch_detail.append(dict(epoch=e, expected_slots=expected[e],
                                 changed_slots=changed, match=ok))
    no_repeat_slots = len(replaced_all) == len(set(replaced_all))

    only_suffix = True
    branch_stays = True
    length_changes = 0
    seen_suffix_ids = set()
    fresh_suffix_ok = True
    branch_nodes = set()
    for s in range(T):
        branch_nodes.add(tr.epoch_tables[0][s][1][t])
    for e in range(EPOCHS):
        for s in range(T):
            tid, path, length = tr.epoch_tables[e][s]
            if path[:t] != tr.trunk_path:
                only_suffix = False
            if path[t] != tr.epoch_tables[0][s][1][t]:
                branch_stays = False
            if e and tid != tr.epoch_tables[e - 1][s][0]:
                old_path = tr.epoch_tables[e - 1][s][1]
                if path[:t + 1] != old_path[:t + 1]:
                    only_suffix = False
                if set(path[t + 1:]) & set(old_path[t + 1:]):
                    only_suffix = False
                if length != tr.epoch_tables[e - 1][s][2]:
                    length_changes += 1
            if e == 0 or tid != tr.epoch_tables[e - 1][s][0]:
                for b in path[t + 1:]:
                    if b in seen_suffix_ids:
                        fresh_suffix_ok = False
                    seen_suffix_ids.add(b)
    groups_stay = (branch_stays
                   and len(branch_nodes) == tr.branch_groups)
    passed = (formula_ok and no_repeat_slots and only_suffix
              and fresh_suffix_ok and groups_stay)
    return dict(pass_=passed, formula_ok=formula_ok,
                no_repeat_slots=no_repeat_slots,
                only_suffix_and_length_change=only_suffix,
                fresh_suffix_ids=fresh_suffix_ok,
                branch_groups_stay=groups_stay,
                branch_groups=tr.branch_groups,
                replaced_slot_count=len(replaced_all),
                replaced_length_changed_count=length_changes,
                epochs=epoch_detail)


def collect_real_ids(tr, count=SKETCH_ID_COUNT):
    """count distinct real block IDs from this trace: recurring blocks
    in first-appearance order followed by one-hit suffix blocks in
    request order, selected at evenly spaced indices over the combined
    ordered pool, so late one-hit blocks (unique field above 2^24) are
    included."""
    t = tr.fam["trunk"]
    recurring = []
    seen = set()
    for table in tr.epoch_tables:
        for _tid, path, _length in table:
            for b in path:
                if b not in seen:
                    seen.add(b)
                    recurring.append(b)
    onehit = array("q")
    for i, (path, _scored) in enumerate(iter_paths(tr)):
        if tr.is_one[i]:
            onehit.extend(path[t:])
    pool = len(recurring) + len(onehit)
    assert pool >= count, f"ID pool {pool} smaller than {count}"
    ids = []
    n_recurring = n_onehit = n_onehit_above = 0
    for i in range(count):
        idx = i * pool // count
        if idx < len(recurring):
            b = recurring[idx]
            n_recurring += 1
        else:
            b = int(onehit[idx - len(recurring)])
            n_onehit += 1
            if unique_of(b) > (1 << 24):
                n_onehit_above += 1
        ids.append(b)
    return ids, dict(pool_size=pool, recurring_pool=len(recurring),
                     onehit_pool=len(onehit), selected=len(ids),
                     distinct_selected=len(set(ids)),
                     selected_recurring=n_recurring,
                     selected_onehit=n_onehit,
                     selected_onehit_unique_above_2pow24=n_onehit_above)


def check_sketch_collisions(ids, width=C):
    """Check 3: for every ordered row pair (a, b), a != b, the share of
    row-a colliding pairs that also collide in row b must lie within
    0.5x-2x of 1/width."""
    buckets = [sketch_buckets(b, width) for b in ids]
    pairs_row = []
    for a in range(4):
        counts = Counter(bk[a] for bk in buckets)
        pairs_row.append(sum(n * (n - 1) // 2 for n in counts.values()))
    detail = []
    passed = True
    for a in range(4):
        for b in range(4):
            if a == b:
                continue
            joint = Counter((bk[a], bk[b]) for bk in buckets)
            pairs_both = sum(n * (n - 1) // 2 for n in joint.values())
            share = pairs_both / pairs_row[a] if pairs_row[a] else 0.0
            ratio = share * width
            ok = 0.5 <= ratio <= 2.0
            passed = passed and ok
            detail.append(dict(row_a=a, row_b=b, pairs_row_a=pairs_row[a],
                               pairs_both=pairs_both,
                               conditional_share=share,
                               ratio_to_1_over_width=ratio, within=ok))
    return dict(pass_=passed, width=width, ids=len(ids), pairs=detail)


def check_sketch_no_underestimate(streams, width=C):
    """Check 4: halving off, sketch estimate never below exact count.
    streams: list of (label, paths). One sketch per stream."""
    detail = []
    passed = True
    for label, paths in streams:
        sketch = [[0] * width for _ in range(4)]
        exact = Counter()
        accesses = 0
        for path in paths:
            accesses += len(path)
            for b in path:
                exact[b] += 1
                bk = sketch_buckets(b, width)
                for row in range(4):
                    sketch[row][bk[row]] += 1
        violations = 0
        min_margin = None
        for b, count in exact.items():
            bk = sketch_buckets(b, width)
            estimate = min(sketch[row][bk[row]] for row in range(4))
            margin = estimate - count
            if margin < 0:
                violations += 1
            min_margin = margin if min_margin is None else min(min_margin,
                                                                margin)
        ok = violations == 0
        passed = passed and ok
        detail.append(dict(stream=label, accesses=accesses,
                           distinct=len(exact), violations=violations,
                           min_estimate_minus_exact=min_margin, within=ok))
    return dict(pass_=passed, width=width, halving="off", streams=detail)


def check_small_equivalence(streams):
    """Check 5: primary vs separate simple implementation, hit depth
    every request and exact counters, D1/D2/D3 2000 requests,
    C = 16 and 64. streams: list of (label, paths)."""
    detail = []
    passed = True
    for label, paths in streams:
        assert len(paths) == SMALL_REQUESTS
        for capacity in SMALL_CAPACITIES:
            for policy in ("lru", "static_admission_lru",
                           "depth_aware_admission", "arc"):
                pc, ph = primary_small_run(paths, capacity, policy)
                sc, sh = simple_run(paths, capacity, policy)
                hit_mismatches = sum(1 for x, y in zip(ph, sh) if x != y)
                counters_equal = pc == sc
                ok = hit_mismatches == 0 and counters_equal
                passed = passed and ok
                detail.append(dict(stream=label, capacity=capacity,
                                   policy=policy, requests=len(paths),
                                   hit_depth_mismatches=hit_mismatches,
                                   counters_exactly_equal=counters_equal,
                                   within=ok))
    return dict(pass_=passed, combinations=detail)


def check_last_block_recurrence(tr):
    """Check 6: share of one-hit requests whose last block appears in
    any later request; must be within 1pp of zero (<= 0.01)."""
    last_block_at = {}
    onehit_requests = 0
    for i, (path, _scored) in enumerate(iter_paths(tr)):
        if tr.is_one[i]:
            onehit_requests += 1
            last_block_at[path[-1]] = i
    recurred = set()
    for i, (path, _scored) in enumerate(iter_paths(tr)):
        for b in path:
            at = last_block_at.get(b)
            if at is not None and i > at:
                recurred.add(b)
    share = len(recurred) / onehit_requests if onehit_requests else 0.0
    return dict(pass_=share <= 0.01, onehit_requests=onehit_requests,
                recurred_last_blocks=len(recurred), share=share,
                threshold=0.01)


def first_paths(tr, count):
    paths = []
    for path, _scored in iter_paths(tr):
        paths.append(path)
        if len(paths) == count:
            break
    return paths


def check_trace_d3(seed):
    t_start = time.perf_counter()
    tr = generate("D3", seed)
    gen_s = time.perf_counter() - t_start
    counters, orphan, timings = run_all_policies(tr, with_orphan=True)
    drift = check_drift(tr)
    recurrence = check_last_block_recurrence(tr)

    t0 = time.perf_counter()
    tr2 = generate("D3", seed)
    counters2, _orphan2, _timings2 = run_all_policies(tr2)
    replay_s = time.perf_counter() - t0
    replay_ok = (tr2.hash == tr.hash and counters2 == counters)

    fam = FAMILIES["D3"]
    exp6 = {
        "exp6_1_replay_identical": replay_ok,
        "exp6_2_bounds_and_w1": all(
            counters[p]["bounds_ok"] and counters[p]["w1_general_equals_hit"]
            for p in counters),
        "exp6_3_unlimited_hit_depth":
            counters["unlimited"]["hit_depth_mismatches"] == 0,
        "exp6_4_length_bounds": (4 <= tr.min_len and tr.max_len <= 64
                                 and tr.min_len >= fam["trunk"] + 1),
        "exp6_5_one_hit_within_1pp":
            abs(tr.realised_one_hit - fam["one_hit"]) <= 0.01,
        "exp6_6_mean_len_within_0p5":
            abs(tr.realised_mean_len - tr.expected_mean_len) <= 0.5,
    }
    checks = {
        "1_exp6_checks_1_to_6": all(exp6.values()),
        "2_slow_drift_formula": drift["pass_"],
        "6_onehit_last_block_recurrence": recurrence["pass_"],
        "7_w1_general_equals_hit": all(
            counters[p]["w1_general_equals_hit"] for p in counters),
    }
    return {
        "family": "D3", "seed": seed, "trace_hash": tr.hash,
        "requests": N_REQUESTS, "warmup": WARMUP, "capacity": C,
        "realised_one_hit": tr.realised_one_hit,
        "target_one_hit": fam["one_hit"],
        "realised_mean_len": tr.realised_mean_len,
        "expected_mean_len": tr.expected_mean_len,
        "min_len": tr.min_len, "max_len": tr.max_len,
        "replacement_events": tr.replacement_events,
        "counters": counters,
        "orphan_share_report_no_threshold": orphan,
        "exp6_subchecks": exp6,
        "drift_check_2": drift,
        "last_block_recurrence_check_6": recurrence,
        "checks": checks,
        "pass": all(checks.values()),
        "runtime_s": {"generation": gen_s, "policies": timings,
                      "replay_total": replay_s,
                      "trace_total": time.perf_counter() - t_start},
    }


# --------------------------------------------------------------------- smoke

def smoke():
    """Tiny synthetic verification only. Generates no D1/D2/D3 trace
    and computes no Experiment 8 result."""
    failures = []

    def expect(name, cond):
        print(f"  smoke {name}: {'ok' if cond else 'FAIL'}")
        if not cond:
            failures.append(name)

    # Hash: deterministic, in range, rows not identical, high unique bits
    # participate (IDs differing only above 2^24 hash differently).
    probe = [encode(DEV_NS, u, d) for u in (5, 10_000_005, 20_000_005)
             for d in (1, 9, 40)]
    expect("hash_deterministic",
           all(sketch_buckets(b, 4096) == sketch_buckets(b, 4096)
               for b in probe))
    expect("hash_range",
           all(0 <= x < 4096 for b in probe for x in sketch_buckets(b, 4096)))
    expect("hash_rows_differ",
           any(len(set(sketch_buckets(b, 4096))) > 1 for b in probe))
    expect("hash_high_unique_bits",
           sketch_buckets(encode(DEV_NS, 20_000_005, 9), 4096)
           != sketch_buckets(encode(DEV_NS, 5, 9), 4096))
    expect("old_hash_range",
           all(0 <= x < 4096 for b in probe
               for x in old_sketch_buckets(b, 4096)))

    # Synthetic family with the same slow-drift formula shape.
    fam = dict(trunk=2, branch=2.0, alpha=0.5,
               dist=("lognormal", 2.5, 0.3), one_hit=0.4,
               drift="slow_formula", templates=40)
    tr = generate("SYNTHETIC", 999, fam=fam, n_requests=2000, warmup=200)
    paths = first_paths(tr, 500)

    drift = check_drift(tr)
    expect("synthetic_drift_formula", drift["pass_"])
    expect("synthetic_last_block_recurrence",
           check_last_block_recurrence(tr)["pass_"])

    for capacity in (4, 16, 64):
        for policy in ("lru", "static_admission_lru",
                       "depth_aware_admission", "arc"):
            pc, ph = primary_small_run(paths, capacity, policy)
            sc, sh = simple_run(paths, capacity, policy)
            expect(f"equivalence_{policy}_C{capacity}",
                   ph == sh and pc == sc and pc["w1_general_equals_hit"])

    shadow = run_admission(iter([(p, True) for p in paths]), 16, False,
                           shadow_old=True)["shadow_decisions"]
    expect("synthetic_shadow_counts",
           shadow["decisions"] == shadow["new_admit"] + shadow["new_bypass"]
           == shadow["old_would_admit"] + shadow["old_would_bypass"])

    no_under = check_sketch_no_underestimate([("synthetic", paths)])
    expect("synthetic_sketch_no_underestimate", no_under["pass_"])

    ids, composition = collect_real_ids(tr, count=1024)
    collisions = check_sketch_collisions(ids)
    # Tiny sample: verify the computation shape only, not the 0.5x-2x
    # threshold, which is defined for 65536 IDs.
    expect("synthetic_collision_computation",
           len(collisions["pairs"]) == 12
           and composition["distinct_selected"] == 1024
           and all(d["pairs_row_a"] >= 0 for d in collisions["pairs"]))

    parent_map = build_parent_map(tr)
    some_path = tr.epoch_tables[0][0][1]
    expect("orphan_share_full_path_zero",
           orphan_share(set(some_path), parent_map, tr.trunk_path) == 0.0)
    expect("orphan_share_missing_parent",
           orphan_share({some_path[-1]}, parent_map, tr.trunk_path) == 1.0)

    analytic = analytic_w_over_c("SYNTHETIC", fam=fam)
    expect("analytic_finite", math.isfinite(analytic["W_over_C"]))

    print("SMOKE", "PASS" if not failures else f"FAIL {failures}")
    return 0 if not failures else 1


# ---------------------------------------------------------------------- main

def main(argv):
    if "--smoke" in argv:
        return smoke()
    analytic = analytic_w_over_c("D3")
    print(f"D3 analytic W/C = {analytic['W_over_C']:.6f} "
          f"(W = {analytic['analytic_W']:.3f}, C = {C}, "
          f"E[L] = {analytic['expected_length']:.6f}, "
          f"branch groups = {analytic['branch_groups']})", flush=True)
    if analytic["W_over_C"] <= 1.5:
        print("ABORT before generating any trace: analytic W/C <= 1.5")
        return 1
    if "--analytic-only" in argv:
        print("Analytic check only; no trace generated.")
        return 0

    out_path = argv[1] if len(argv) > 1 else "exp6b_results.json"
    t_start = time.perf_counter()
    results = {
        "experiment": 8,
        "hypothesis": "6b",
        "label": ("simulator correctness only (slow drift, LogNormal, "
                  "sketch); no policy comparison, no CSR comparison, "
                  "no held-out trace"),
        "numpy_version": np.__version__,
        "python_version": sys.version.split()[0],
        "analytic_W_over_C_D3": analytic,
        "traces": [],
    }

    for seed in SEEDS["D3"]:
        print(f"running D3 seed {seed} ...", flush=True)
        r = check_trace_d3(seed)
        print(f"  pass={r['pass']} checks={r['checks']} "
              f"runtime={r['runtime_s']['trace_total']:.1f}s", flush=True)
        results["traces"].append(r)

    print("check 3: sketch row-pair collisions on 65536 real IDs ...",
          flush=True)
    tr3101 = generate("D3", 3101)
    assert tr3101.hash == results["traces"][0]["trace_hash"]
    ids, composition = collect_real_ids(tr3101)
    collisions = check_sketch_collisions(ids)
    collisions["id_composition"] = composition
    collisions["trace_hash"] = tr3101.hash
    collisions["pass"] = (collisions.pop("pass_")
                          and composition["distinct_selected"] == SKETCH_ID_COUNT
                          and composition["selected_onehit_unique_above_2pow24"] > 0)
    results["check_3_sketch_collisions"] = collisions
    print(f"  pass={collisions['pass']} composition={composition}",
          flush=True)

    print("checks 4-5: small streams D1/D2/D3, 2000 requests ...",
          flush=True)
    streams = []
    stream_hashes = {}
    for family, seed in SMALL_STREAMS:
        tr = tr3101 if family == "D3" else generate(family, seed)
        streams.append((f"{family}_seed{seed}", first_paths(tr, SMALL_REQUESTS)))
        stream_hashes[f"{family}_seed{seed}"] = tr.hash
    no_under = check_sketch_no_underestimate(streams)
    no_under["pass"] = no_under.pop("pass_")
    no_under["stream_trace_hashes"] = stream_hashes
    results["check_4_sketch_no_underestimate"] = no_under
    print(f"  check4 pass={no_under['pass']}", flush=True)
    equivalence = check_small_equivalence(streams)
    equivalence["pass"] = equivalence.pop("pass_")
    equivalence["stream_trace_hashes"] = stream_hashes
    results["check_5_small_equivalence"] = equivalence
    print(f"  check5 pass={equivalence['pass']}", flush=True)

    print("report only: D2 seed 2101 old-sketch shadow ...", flush=True)
    tr_d2 = generate("D2", 2101)
    shadow_run = run_admission(iter_paths(tr_d2), C, False, shadow_old=True)
    results["shadow_report_no_threshold"] = dict(
        family="D2", seed=2101, trace_hash=tr_d2.hash, capacity=C,
        policy="static_admission_lru",
        decisions=shadow_run["shadow_decisions"])
    print(f"  shadow decisions={shadow_run['shadow_decisions']}", flush=True)

    results["checks_summary"] = {
        "1_exp6_checks_1_to_6_D3": all(
            r["checks"]["1_exp6_checks_1_to_6"] for r in results["traces"]),
        "2_slow_drift_formula_D3": all(
            r["checks"]["2_slow_drift_formula"] for r in results["traces"]),
        "3_sketch_row_pair_collisions": collisions["pass"],
        "4_sketch_no_underestimate_halving_off": no_under["pass"],
        "5_small_equivalence": equivalence["pass"],
        "6_onehit_last_block_recurrence_D3": all(
            r["checks"]["6_onehit_last_block_recurrence"]
            for r in results["traces"]),
        "7_w1_general_equals_hit_D3": all(
            r["checks"]["7_w1_general_equals_hit"] for r in results["traces"]),
    }
    results["pass"] = all(results["checks_summary"].values())
    results["runtime_s_total"] = time.perf_counter() - t_start
    with open(out_path, "w") as f:
        json.dump(results, f, indent=1)
    print("OVERALL", "PASS" if results["pass"] else "FAIL",
          results["checks_summary"], "->", out_path)
    return 0 if results["pass"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
