#!/usr/bin/env python3
"""Experiment 11 exporter. May import the primary simulator.

Confirms committed trace hashes, writes small-stream paths, naive hit
depths and primary counters, and all D3 paths for seeds 3101/3102.
Protocol: EXP8B_CSR_ACCOUNTING_PROTOCOL.md (committed before the run).
Usage: python3 exp8b_exporter.py [output_dir]
"""
import hashlib
import json
import os
import struct
import sys
from array import array

import exp6b_generator_simulator as sim

EXPECTED_HASHES = {
    "D1_seed1101": "3422146e474598ca6e73510d1b0c0b7d86c94575081328947e1ec5206e3b6a36",
    "D2_seed2101": "7cce012388879a3c345b49f1a97dce06d21506119e98861b2a1eda9d10af5942",
    "D3_seed3101": "ca503612345ac36780e91f6b3dab45f14926861f302cb6918529393d6e6ddb85",
    "D3_seed3102": "dd7fd0b8bbddac99719f0d54b87c27786192420919dfbd07e8b95a35620dfd2a",
}
POLICIES = ("lru", "static_admission_lru", "depth_aware_admission", "arc")
COUNTER_FIELDS = ("saved_w", "total_w", "hit_blocks", "total_len",
                  "admissions", "evictions", "bypasses")


def write_paths_bin(path, paths):
    h = hashlib.sha256()
    count = 0
    with open(path, "wb") as f:
        for p in paths:
            head = struct.pack("<H", len(p))
            body = array("q", p)
            if sys.byteorder == "big":
                body.byteswap()
            data = head + body.tobytes()
            f.write(data)
            h.update(data)
            count += 1
    return count, h.hexdigest()


def main(argv):
    out_dir = argv[1] if len(argv) > 1 else "exp8b_data"
    os.makedirs(out_dir, exist_ok=True)
    manifest = {"expected_hashes": EXPECTED_HASHES, "hashes_confirmed": {},
                "small_streams": [], "full_d3": []}
    traces = {}
    for family, seed in sim.SMALL_STREAMS:
        tr = sim.generate(family, seed)
        traces[(family, seed)] = tr
        key = f"{family}_seed{seed}"
        manifest["hashes_confirmed"][key] = (tr.hash == EXPECTED_HASHES[key])
        paths = sim.first_paths(tr, sim.SMALL_REQUESTS)
        combos = []
        for capacity in sim.SMALL_CAPACITIES:
            for policy in POLICIES:
                pc, ph = sim.primary_small_run(paths, capacity, policy)
                _sc, sh = sim.simple_run(paths, capacity, policy)
                combos.append({
                    "capacity": capacity, "policy": policy,
                    "naive_hit_depths": sh,
                    "primary_hit_depth_mismatches_vs_naive":
                        sum(1 for x, y in zip(ph, sh) if x != y),
                    "primary_counters": {k: pc[k] for k in COUNTER_FIELDS},
                })
        manifest["small_streams"].append({
            "family": family, "seed": seed, "trace_hash": tr.hash,
            "requests": len(paths),
            "paths": [list(p) for p in paths], "combinations": combos})
        print(f"small {key} hash_ok={manifest['hashes_confirmed'][key]}",
              flush=True)
    for seed in (3101, 3102):
        tr = traces.get(("D3", seed)) or sim.generate("D3", seed)
        key = f"D3_seed{seed}"
        manifest["hashes_confirmed"][key] = (tr.hash == EXPECTED_HASHES[key])
        fname = f"exp8b_d3_{seed}_paths.bin"
        count, sha = write_paths_bin(
            os.path.join(out_dir, fname),
            (p for p, _scored in sim.iter_paths(tr)))
        manifest["full_d3"].append({
            "seed": seed, "trace_hash": tr.hash, "requests": count,
            "paths_file": fname, "paths_file_sha256": sha})
        print(f"full {key} requests={count} hash_ok="
              f"{manifest['hashes_confirmed'][key]}", flush=True)
    with open(os.path.join(out_dir, "exp8b_manifest.json"), "w") as f:
        json.dump(manifest, f)
    ok = all(manifest["hashes_confirmed"].values())
    print("HASHES", "ALL CONFIRMED" if ok else "MISMATCH",
          manifest["hashes_confirmed"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
