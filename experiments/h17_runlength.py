"""H17: how much do the heavy-load (u = 0.75) results depend on the run length?

    python -X utf8 experiments/h17_runlength.py     (about 3-4 minutes, CPU only; writes experiments/results/h17_runlength.json)

At u = 0.75 the background alone loads the link to 0.75 and the orchestrator's own transfers push it towards saturation, so the queue grows during the run and the absolute
P99 is a transient, not a steady state. This script repeats one heavy-load cell (agentic_loop@0.5, u = 0.75) with 750 / 1500 / 3000 requests.
PREDICTIONS, fixed before running: (1) the absolute P99 of LRU, always-prefetch and static rules grows clearly with the number of requests (it is a transient);
(2) the sign of "v2 gate minus best static" does not change with run length, and its magnitude grows with it (the gate keeps the queue from growing as fast).
If (2) fails, the heavy-load win reported in RESEARCH_STATUS.md is an artefact of the run length and must be withdrawn.
Seeds 100-119. SIMULATED, assumed tier parameters.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from experiments.h17_accuracy_sweep import static  # noqa: E402
from orchestrator.bench import mean_ci  # noqa: E402
from orchestrator.engine import Config, Engine  # noqa: E402
from orchestrator.policies import AdaptiveGateV2, AlwaysPrefetch, LRUDemand  # noqa: E402

SEEDS = list(range(100, 120))
LENGTHS = [750, 1500, 3000]


def main() -> None:
    variants = [LRUDemand, AlwaysPrefetch, static(0.35), static(0.5), static(0.65), AdaptiveGateV2]
    out = {"experiment": "H17 run-length sensitivity", "evidence_class": "simulated", "scenario": "agentic_loop@0.5", "background": {"DRAM": 0.75}, "seeds": SEEDS, "lengths": {}}
    for n in LENGTHS:
        rows = {v.name: [Engine(Config(scenario="agentic_loop@0.5", seed=s, bg_util={"DRAM": 0.75}, requests=n), v()).run() for s in SEEDS] for v in variants}
        best = min((k for k in rows if k.startswith("static_")), key=lambda k: sum(r["p99_ms"] for r in rows[k]))
        d, ci = mean_ci([a["p99_ms"] - b["p99_ms"] for a, b in zip(rows["adaptive_gate_v2"], rows[best])])
        print(f"\n{n} requests: P99 (ms) " + "  ".join(f"{k} {mean_ci([r['p99_ms'] for r in rs])[0]:.0f}" for k, rs in rows.items()))
        print(f"   v2 gate minus best static in hindsight ({best}): {d:+.0f} ± {ci:.0f} ms  ({100 * d / mean_ci([r['p99_ms'] for r in rows[best]])[0]:+.0f}%)")
        out["lengths"][str(n)] = {"p99_ms": {k: mean_ci([r["p99_ms"] for r in rs])[0] for k, rs in rows.items()}, "best_static": best,
                                  "v2_minus_best_static_ms": d, "ci95": ci, "relative": d / mean_ci([r["p99_ms"] for r in rows[best]])[0]}
    with open(os.path.join(ROOT, "experiments", "results", "h17_runlength.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
