"""LFU baseline: how much of the orchestrator's gain is plain frequency-based eviction, and how much needs prediction?

    python -X utf8 experiments/lfu_baseline.py        (about 3 minutes, seeds 0-19, CPU only)
Writes experiments/results/lfu_baseline.json. SIMULATED; assumed tier parameters; paired differences versus the LRU baseline (`lru_demand`) on identical traces.

Why this experiment exists: a public reader pointed out that classic LRU/LFU-style eviction is the usual alternative to predicting what comes next. `NEXT_EXPERIMENTS.md`
listed LFU as an "also compare" baseline for H16 but it had not been run. This script runs it. It is a POST-HOC check (it was not pre-registered), and no parameter was tuned:
LFU uses the engine's existing exponentially decayed access count (`Context.access_score`, Config.decay) as the frequency, so it is an aging LFU, not a pure count.

Policies (none of the first two prefetches; the last four are the repository's own):
  lfu_decayed       evict the block of the session with the lowest decayed access count; waterfall demotion; no prefetch
  lfu_static        the same eviction plus the static accuracy > 0.5 prefetch rule (`static_threshold`)
  static_threshold  LRU eviction plus the static prefetch rule
  adaptive_v2       reuse-score eviction (decayed count plus a bonus for the predicted next session) plus the load-aware gate v2
  always_prefetch   LRU eviction plus prefetch every request
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from orchestrator import policies as P  # noqa: E402
from orchestrator.bench import mean_ci  # noqa: E402
from orchestrator.engine import Config, run_one  # noqa: E402
from orchestrator.workload import SCENARIOS  # noqa: E402

SEEDS = list(range(20))
BG = {"idle link": {}, "background 50% on the DRAM link": {"DRAM": 0.5}}
BASELINE = "lru_demand"
POLS = [BASELINE, "lfu_decayed", "static_threshold", "lfu_static", "adaptive_v2", "always_prefetch"]


def _lfu_victim(lru_order, ctx):
    # lowest decayed access count; ties go to the least recently used (index in lru_order)
    return min(enumerate(lru_order), key=lambda ib: (ctx.access_score.get(ib[1][0], 0.0), ib[0]))[1]


class LFUDecayed(P.LRUDemand):
    name = "lfu_decayed"

    def hbm_victim(self, lru_order, ctx):
        return _lfu_victim(lru_order, ctx)


class LFUStatic(P.StaticThreshold):
    name = "lfu_static"

    def hbm_victim(self, lru_order, ctx):
        return _lfu_victim(lru_order, ctx)


def register() -> None:
    """Adds the two LFU policies to the policy registry used by `run_one` (idempotent). `orchestrator.bench` is not affected: it is imported before this runs."""
    for c in (LFUDecayed, LFUStatic):
        P.ALL_POLICIES[c.name] = c


def main() -> int:
    register()
    cells = []
    print(f"{'scenario':13s} {'background':32s} " + " ".join(f"{p:>17s}" for p in POLS[1:]))
    for sc in SCENARIOS:
        for bg_name, bg in BG.items():
            rows = {p: [run_one(Config(scenario=sc, seed=s, bg_util=dict(bg)), p) for s in SEEDS] for p in POLS}
            base_p99 = [r["p99_ms"] for r in rows[BASELINE]]
            cell = {"scenario": sc, "background": bg_name, "policies": {}}
            out = []
            for p in POLS:
                entry = {"hbm_block_hit_rate": sum(r["hbm_block_hit_rate"] for r in rows[p]) / len(SEEDS),
                         "p99_ms_mean": sum(r["p99_ms"] for r in rows[p]) / len(SEEDS)}
                if p != BASELINE:
                    d = [a - b for a, b in zip((r["p99_ms"] for r in rows[p]), base_p99)]
                    mu, ci = mean_ci(d)
                    pct = 100 * mu / (sum(base_p99) / len(base_p99))
                    entry["p99_paired_vs_lru"] = {"diff_ms": mu, "ci95": ci, "pct": pct, "significant": abs(mu) > ci}
                    out.append(f"{pct:+7.1f}%{'*' if abs(mu) > ci else ' '}")
                cell["policies"][p] = entry
            cells.append(cell)
            print(f"{sc:13s} {bg_name:32s} " + " ".join(f"{o:>17s}" for o in out))
    payload = {
        "experiment": "EXP-LFU-001",
        "note": "post hoc, not pre-registered; simulated tiers with assumed parameters; * = 95% CI of the paired P99 difference excludes 0 (no multiple-comparison correction)",
        "seeds": SEEDS,
        "cells": cells,
    }
    path = os.path.join(ROOT, "experiments", "results", "lfu_baseline.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote", os.path.relpath(path, ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
