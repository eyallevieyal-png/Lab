#!/usr/bin/env python3
"""Stage A integrity check, separate and read-only, run BEFORE --analyze.

Agreed on the board before the raw file existed (debates 44/45/46,
task 660): any failure below except the drift-pairing snapshot check
means INVALID with no scientific label. A drift-pairing failure voids
only the drift comparison. This script reads the raw JSON and prints
pass/fail per check; it computes no policy comparison.

Usage: python3 stage_a_integrity_check.py raw_counters.json
"""
import json
import sys

EXPECTED = {("D2", "on"): [2103, 2104, 2105, 2106, 2107, 2108],
            ("D2", "off"): [2103, 2104, 2105, 2106, 2107, 2108],
            ("D3", "on"): [3103, 3104, 3105, 3106, 3107, 3108],
            ("D3", "off"): [3103, 3104, 3105, 3106, 3107, 3108]}
ARMS = ("lru", "static_m1", "static_exact_m1", "arc", "unlimited")
FINITE = ("lru", "static_m1", "static_exact_m1", "arc")


def main(path):
    raw = json.load(open(path))
    checks = {}

    gates = raw.get("gates", {})
    checks["gates_pass"] = gates.get("pass") is True
    checks["capacity_4096"] = raw.get("capacity") == 4096

    traces = raw.get("traces", [])
    checks["trace_count_24"] = len(traces) == 24
    by_cell = {}
    for t in traces:
        by_cell.setdefault((t["family"], t["drift"]), []).append(t)
    checks["cells_and_seeds_exact"] = all(
        sorted(t["seed"] for t in by_cell.get(cell, [])) == seeds
        for cell, seeds in EXPECTED.items()) and len(by_cell) == 4

    # D3 drift-on replacement events: 188 (Exp8 formula), drift-off 0.
    checks["d3_replacement_events"] = all(
        t["replacement_events"] == (188 if t["drift"] == "on" else 0)
        for t in traces if t["family"] == "D3")
    checks["d2_replacement_events"] = all(
        t["replacement_events"] == (96 if t["drift"] == "on" else 0)
        for t in traces if t["family"] == "D2")

    counter_ok = True
    ceiling_ok = True
    same_trace_ok = True
    for t in traces:
        if set(t["arms"]) != set(ARMS):
            counter_ok = False
            continue
        ref = None
        for arm in ARMS:
            c = t["arms"][arm]["counters"]
            if not (c.get("bounds_ok") is True
                    and c.get("w1_general_equals_hit") is True
                    and c.get("bound_violations") == 0
                    and c.get("scored_requests") == 180000
                    and 0.0 <= c.get("csr", -1) <= 1.0):
                counter_ok = False
            if arm in FINITE and c.get("max_cache", 10 ** 9) > 4096:
                counter_ok = False
            # Same trace for every arm: total weight/length/accesses equal.
            key = (c.get("total_w"), c.get("total_len"), c.get("accesses"))
            if ref is None:
                ref = key
            elif key != ref:
                same_trace_ok = False
        unl = t["arms"]["unlimited"]["counters"]
        if unl.get("hit_depth_mismatches", 0) != 0:
            counter_ok = False
        # Ceiling: unlimited CSR >= every finite arm on the same trace.
        if any(unl["csr"] + 1e-12 < t["arms"][a]["counters"]["csr"]
               for a in FINITE):
            ceiling_ok = False
    checks["counters_bounds_w1_scored"] = counter_ok
    checks["same_trace_fields_equal"] = same_trace_ok
    checks["unlimited_ceiling"] = ceiling_ok

    # Drift pairing via orphan snapshots (debate 46): D2 first 10
    # snapshots identical on/off, D3 first 2, per seed and finite arm.
    pairing = {}
    for fam, k in (("D2", 10), ("D3", 2)):
        ok = True
        on = {t["seed"]: t for t in by_cell.get((fam, "on"), [])}
        off = {t["seed"]: t for t in by_cell.get((fam, "off"), [])}
        for seed in EXPECTED[(fam, "on")]:
            for arm in FINITE:
                a = on[seed]["arms"][arm]["orphan"]["snapshots"][:k]
                b = off[seed]["arms"][arm]["orphan"]["snapshots"][:k]
                if a != b:
                    ok = False
        pairing[fam] = ok
    checks["drift_pairing_snapshots"] = pairing

    hard = {k: v for k, v in checks.items()
             if k != "drift_pairing_snapshots"}
    verdict = ("VALID" if all(hard.values()) else "INVALID")
    print(json.dumps(dict(checks=checks, verdict=verdict,
                          drift_comparison_void=not all(pairing.values())),
                     indent=1))
    return 0 if verdict == "VALID" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
