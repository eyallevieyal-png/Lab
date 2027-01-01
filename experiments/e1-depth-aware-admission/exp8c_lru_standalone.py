#!/usr/bin/env python3
"""Experiment 14 standalone LRU scorer (Exp8c).

Imports nothing from the primary simulator; own LRU via OrderedDict.
Protocol: EXP8C_LRU_STANDALONE_PROTOCOL.md (committed before the run).
Usage: python3 exp8c_lru_standalone.py <data_dir> <output_json>
data_dir holds exp8b_d3_3101_paths.bin and exp8b_d3_3102_paths.bin
(record: uint16 length, then that many int64 block ids).
"""
import hashlib
import json
import os
import platform
import struct
import sys
from array import array
from collections import OrderedDict

WARMUP = 20_000
CAPACITY = 4096
EXPECTED_SHA256 = {
    3101: "be90eabb7aa51b59252a671b17fb622e8def6897978f7031a3668aa8345b68dc",
    3102: "5ab3eb8f3c5160db88b8c9d5131d2e90954d8b7b738f1578c0009039f36847ba",
}
# saved_w, total_w, hit_blocks, total_len, full_hits, admissions,
# evictions, already_present (protocol, fixed)
TARGETS = {
    3101: (26687485, 175685852, 2274596, 7581904, 17016, 5890842,
           5886746, 2196),
    3102: (24577393, 172534603, 2235834, 7517389, 17226, 5865566,
           5861470, 1785),
}
FIELDS = ("saved_w", "total_w", "hit_blocks", "total_len", "full_hits",
          "admissions", "evictions", "already_present")


def load_paths(path):
    with open(path, "rb") as f:
        data = f.read()
    sha = hashlib.sha256(data).hexdigest()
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
    return sha, flat, starts, lengths


def run(flat, starts, lengths, capacity, refresh, warmups):
    """One pass. Returns {warmup: counters} sharing admissions etc."""
    cache = OrderedDict()
    scored = {w: dict.fromkeys(FIELDS, 0) for w in warmups}
    admissions = evictions = already_present = 0
    for i in range(len(lengths)):
        start, length = starts[i], lengths[i]
        path = flat[start:start + length]
        h = 0
        for b in path:
            if b in cache:
                h += 1
            else:
                break
        for w, c in scored.items():
            if i >= w:
                c["saved_w"] += h * (h + 1) // 2
                c["total_w"] += length * (length + 1) // 2
                c["hit_blocks"] += h
                c["total_len"] += length
                if h == length:
                    c["full_hits"] += 1
        if refresh:
            for b in path:
                if b in cache:
                    cache.move_to_end(b)
        for b in path[h:]:
            if b in cache:
                if refresh:
                    cache.move_to_end(b)
                already_present += 1
            else:
                if len(cache) >= capacity:
                    cache.popitem(last=False)
                    evictions += 1
                cache[b] = None
                admissions += 1
    for c in scored.values():
        c["admissions"] = admissions
        c["evictions"] = evictions
        c["already_present"] = already_present
    return scored


def self_test():
    """Pre-run hand cases (Claude review, debate 37). Synthetic only."""
    def counters(paths, refresh):
        flat=array("q"); starts=[]; lengths=[]
        for path in paths:
            starts.append(len(flat)); lengths.append(len(path)); flat.extend(path)
        return run(flat, starts, lengths, 3, refresh, (0,))[0]
    cases=[
        ([[1,2,3],[1,2,4],[5,2]], True,  (3,15,2,8,0,5,2,1)),
        ([[1,2,3],[1,2,4],[5,2]], False, (3,15,2,8,0,6,3,0)),
        ([[1,2,3],[1,2,4],[1,2]], True,  (6,15,4,8,1,4,1,0)),
        ([[1,2,3],[1,2,4],[1,2]], False, (3,15,2,8,0,6,3,0)),
        ([[1,2,3],[4,1]], True,          (0,9,0,5,0,4,1,1)),
    ]
    out=[]
    for paths, refresh, expected in cases:
        got=counters(paths, refresh)
        tup=tuple(got[f] for f in FIELDS)
        assert tup==expected, (paths, refresh, tup, expected)
        out.append({"paths":paths,"refresh":refresh,"counters":got})
    return out


def main(argv):
    data_dir, out_path = argv[1], argv[2]
    results = {"python_version": platform.python_version(), "self_test": self_test(), "seeds": {}}
    check1 = check2 = check3 = True
    for seed in (3101, 3102):
        sha, flat, starts, lengths = load_paths(os.path.join(
            data_dir, f"exp8b_d3_{seed}_paths.bin"))
        sha_ok = sha == EXPECTED_SHA256[seed]
        main_run = run(flat, starts, lengths, CAPACITY, True,
                       (WARMUP, 19999, 20001, 0))
        counters = main_run[WARMUP]
        target = dict(zip(FIELDS, TARGETS[seed]))
        exact = counters == target
        fifo = run(flat, starts, lengths, CAPACITY, False,
                   (WARMUP,))[WARMUP]
        fifo_misses = (fifo["saved_w"] != target["saved_w"]
                       and fifo["hit_blocks"] != target["hit_blocks"])
        cap4095 = run(flat, starts, lengths, 4095, True,
                      (WARMUP,))[WARMUP]
        check1 = check1 and sha_ok and len(lengths) == 200_000
        check2 = check2 and exact
        check3 = check3 and fifo_misses
        results["seeds"][str(seed)] = {
            "requests": len(lengths),
            "paths_file_sha256": sha,
            "sha256_matches_exp8b_results": sha_ok,
            "counters": counters,
            "targets": target,
            "exact_match": exact,
            "fifo_fault_control": fifo,
            "fifo_misses_saved_w_and_hit_blocks": fifo_misses,
            "capacity_4095_no_threshold": cap4095,
            "warmup_19999_no_threshold": main_run[19999],
            "warmup_20001_no_threshold": main_run[20001],
            "total_prefix_hits_all_requests_no_threshold": main_run[0]["hit_blocks"],
        }
        print(f"seed {seed}: exact={exact} sha_ok={sha_ok} "
              f"fifo_misses={fifo_misses} counters={counters}",
              flush=True)
        del flat, starts, lengths
    results["check1_sha256"] = check1
    results["check2_exact_counters"] = check2
    results["check3_fifo_fault_control"] = check3
    if check1 and check2 and check3:
        verdict = "PASS"
    elif check1 and check2 and not check3:
        verdict = "NOT DISCRIMINATING"
    else:
        verdict = "FAIL"
    results["verdict"] = verdict
    with open(out_path, "w") as f:
        json.dump(results, f, indent=1)
    print("EXP14", verdict, f"check1={check1} check2={check2} "
          f"check3={check3}", "->", out_path)
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
