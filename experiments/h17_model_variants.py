"""H17 diagnosis, step 4: which assumption of the analytic stall model makes its break-even accuracy too high?

    python -X utf8 experiments/h17_model_variants.py     (instant; reads experiments/results/h17_breakeven_vs_engine.json, writes h17_model_variants.json)

Hypothesis (POST-HOC, formed after steps 1-3 had ruled out the load estimate, the own-load level and serving-queue amplification): the model treats the orchestrator's own
transfers (including wasted prefetches) as random arrivals into an M/D/1 queue, so a wasted prefetch delays the next demand fetch by the queue wait `w`. In the engine the
own traffic is scheduled: a prefetch is issued right after the current demand fetch and the next request arrives, on average, 3.3 transfer times later, so a wasted prefetch has
usually finished before it can delay anything.

Model variants (same structure as src.kv_prefetch.analytic_stall, mean stall per epoch in transfer times):
  A  the model as used by the gate: wait computed from background + own load  rho = u + (2 - p) / period
  B  own traffic does not queue: wait computed from the background load only  rho = u
PREDICTION, fixed before running: B's break-even is within 0.15 of the empirical break-even on mean STALL at every u in {0, 0.25, 0.5}, and A's is not (A is 0.24 / 0.36 / 0.71).
If B misses by more than 0.15 anywhere, "own traffic is scheduled, not random" is at best part of the explanation.
This is a model fit to the same seeds the empirical numbers came from; it is NOT a confirmation. A confirmation needs fresh seeds and another workload (see the roadmap).
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.kv_prefetch import md1_wait  # noqa: E402

GAMMA = 0.02


def stall(u: float, p: float, lead: float, period: float, own_queues: bool) -> float:
    rho_react = u + (1 / period if own_queues else 0.0)
    rho = u + ((2 - p) / period if own_queues else 0.0)
    w, w_react = md1_wait(rho), md1_wait(rho_react)
    if w == float("inf") or w_react == float("inf"):
        return float("inf")
    reactive = 1 + w_react
    predictive = p * max(0.0, w + 1 - lead) + (1 - p) * (1 + w) + GAMMA
    return predictive - reactive


def breakeven(u: float, lead: float, period: float, own_queues: bool, tol: float = 1e-4):
    f = lambda p: stall(u, p, lead, period, own_queues)  # noqa: E731    (predictive minus reactive; decreasing in p)
    if f(1.0) > 0:
        return None
    if f(0.0) <= 0:
        return 0.0
    lo, hi = 0.0, 1.0
    while hi - lo > tol:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
    return (lo + hi) / 2


def main() -> None:
    src = json.load(open(os.path.join(ROOT, "experiments", "results", "h17_breakeven_vs_engine.json"), encoding="utf-8"))
    out = {"experiment": "H17 model variants", "evidence_class": "simulated + analytic", "prediction": "B within 0.15 of empirical stall break-even at every u; A not", "loads": {}}
    ok_b = True
    print("   u   | analytic A (own load queues) | analytic B (background only) | empirical: mean stall   mean latency   P99")
    for u, d in src["loads"].items():
        lead = d["lead_period_transfer_times"]
        a = breakeven(round(float(u) * 20) / 20, lead, lead, True)
        b = breakeven(round(float(u) * 20) / 20, lead, lead, False)
        es, el, ep = d["empirical_breakeven_stall"], d["empirical_breakeven_mean"], d["empirical_breakeven_p99"]
        gap_b = abs((b or 0.0) - (es or 0.0))
        ok_b &= gap_b <= 0.15
        out["loads"][u] = {"analytic_A": a, "analytic_B": b, "empirical_stall": es, "empirical_latency": el, "empirical_p99": ep, "abs_gap_B_vs_stall": gap_b}
        print(f"  {u:4s} | {a:28.3f} | {b:28.3f} | {es:10.3f}            {el:8.3f}   {ep:8.3f}   (|B - stall| = {gap_b:.3f})")
    out["prediction_held"] = bool(ok_b)
    print("\nprediction (B within 0.15 of the empirical mean-stall break-even at every u):", "HELD" if ok_b else "FAILED")
    with open(os.path.join(ROOT, "experiments", "results", "h17_model_variants.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
