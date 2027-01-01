#!/usr/bin/env python3
"""Experiment 11 scorer. Imports nothing from the primary simulator,
uses no prefix table, standard library only. Loops block by block,
adding the 1-based position d of each block.
Protocol: EXP8B_CSR_ACCOUNTING_PROTOCOL.md (committed before the run).
Usage: python3 exp8b_scorer.py [data_dir] [output_json]
"""
import json
import os
import struct
import sys
from array import array

WARMUP = 20_000
TARGETS = {  # saved_w, total_w, hit_blocks, total_len (protocol, fixed)
    3101: (68883903, 175685852, 3750681, 7581904),
    3102: (65770297, 172534603, 3687527, 7517389),
}
FIELDS = ("saved_w", "total_w", "hit_blocks", "total_len")


def add_request(counters, hit_depth, length):
    for d in range(1, hit_depth + 1):
        counters["saved_w"] += d
        counters["hit_blocks"] += 1
    for d in range(1, length + 1):
        counters["total_w"] += d
        counters["total_len"] += 1


def zero():
    return {k: 0 for k in FIELDS}


def load_flat(path):
    """Return (flat int64 array, starts list, lengths list)."""
    with open(path, "rb") as f:
        data = f.read()
    flat = array("q")
    starts, lengths = [], []
    offset = 0
    while offset < len(data):
        (length,) = struct.unpack_from("<H", data, offset)
        offset += 2
        starts.append(len(flat))
        lengths.append(length)
        chunk = array("q")
        chunk.frombytes(data[offset:offset + 8 * length])
        if sys.byteorder == "big":
            chunk.byteswap()
        flat.extend(chunk)
        offset += 8 * length
    return flat, starts, lengths


def score_full(flat, starts, lengths):
    seen = set()
    scored, warmup0 = zero(), zero()
    for i in range(len(lengths)):
        start, length = starts[i], lengths[i]
        h = 0
        for j in range(length):
            if flat[start + j] in seen:
                h += 1
            else:
                break
        add_request(warmup0, h, length)
        if i >= WARMUP:
            add_request(scored, h, length)
        for j in range(length):
            seen.add(flat[start + j])
    # Share whose last block never appears in any later request.
    later = set()
    never = 0
    for i in range(len(lengths) - 1, -1, -1):
        start, length = starts[i], lengths[i]
        if flat[start + length - 1] not in later:
            never += 1
        for j in range(length):
            later.add(flat[start + j])
    return scored, warmup0, never


def main(argv):
    data_dir = argv[1] if len(argv) > 1 else "exp8b_data"
    out_path = argv[2] if len(argv) > 2 else "exp8b_results.json"
    with open(os.path.join(data_dir, "exp8b_manifest.json")) as f:
        manifest = json.load(f)
    results = {"hashes_confirmed": manifest["hashes_confirmed"],
               "small_combinations": [], "full_d3": []}

    # Check 1: 24 small-stream combinations vs primary counters.
    check1 = True
    for stream in manifest["small_streams"]:
        paths = stream["paths"]
        for combo in stream["combinations"]:
            counters = zero()
            for path, h in zip(paths, combo["naive_hit_depths"]):
                add_request(counters, h, len(path))
            primary = combo["primary_counters"]
            equal = all(counters[k] == primary[k] for k in FIELDS)
            check1 = check1 and equal
            results["small_combinations"].append({
                "family": stream["family"], "seed": stream["seed"],
                "capacity": combo["capacity"], "policy": combo["policy"],
                "scorer_counters": counters,
                "primary_counters": primary,
                "counters_equal": equal,
                "admissions": primary["admissions"],
                "evictions": primary["evictions"],
                "bypasses": primary["bypasses"],
                "primary_hit_depth_mismatches_vs_naive":
                    combo["primary_hit_depth_mismatches_vs_naive"]})
    results["check1_24_combinations_equal"] = check1
    results["combinations_count"] = len(results["small_combinations"])

    # Checks 2-4: full D3 both seeds.
    check2 = check3 = check4 = True
    for entry in manifest["full_d3"]:
        seed = entry["seed"]
        flat, starts, lengths = load_flat(
            os.path.join(data_dir, entry["paths_file"]))
        scored, warmup0, never = score_full(flat, starts, lengths)
        target = dict(zip(FIELDS, TARGETS[seed]))
        exact = scored == target
        negative = (warmup0["total_w"] != target["total_w"]
                    and warmup0["total_len"] != target["total_len"])
        share = never / len(lengths)
        share_ok = abs(share - 0.65) <= 0.01
        check2 = check2 and exact
        check3 = check3 and negative
        check4 = check4 and share_ok
        results["full_d3"].append({
            "seed": seed, "requests": len(lengths),
            "trace_hash": entry["trace_hash"],
            "paths_file_sha256": entry["paths_file_sha256"],
            "scored_counters": scored, "targets": target,
            "exact_match": exact,
            "warmup0_total_w": warmup0["total_w"],
            "warmup0_total_len": warmup0["total_len"],
            "negative_control_differs": negative,
            "last_block_never_later_count": never,
            "last_block_never_later_share": share,
            "share_within_1pp_of_0p65": share_ok})
        print(f"D3 seed {seed}: scored={scored} exact={exact} "
              f"share={share:.6f}", flush=True)
        del flat, starts, lengths
    results["check2_full_d3_exact"] = check2
    results["check3_negative_control"] = check3
    results["check4_last_block_share"] = check4
    results["pass"] = bool(check1 and check2 and check3 and check4
                           and all(manifest["hashes_confirmed"].values()))
    with open(out_path, "w") as f:
        json.dump(results, f, indent=1)
    print("EXP11", "PASS" if results["pass"] else "FAIL",
          f"check1={check1} check2={check2} check3={check3} check4={check4}",
          "->", out_path)
    return 0 if results["pass"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
