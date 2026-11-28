"""H17 diagnosis, step 3: does the analytic break-even accuracy used by the gate match where prefetching actually stops paying in the engine?

    python -X utf8 experiments/h17_breakeven_vs_engine.py     (about 5 minutes, CPU only; writes experiments/results/h17_breakeven_vs_engine.json)

For each background load u and each predictor accuracy (controlled by `agentic_loop@p`), run LRU (no prefetch) and always-prefetch, find the accuracy at which always-prefetch's
mean latency (and P99) stops being worse than LRU's (empirical break-even, linear interpolation), and compare it with `analytic_breakeven(u, gamma, lead, period)` evaluated with
exactly the quantities the v2 gate uses. Also compares the link load the analytic model ASSUMES the orchestrator adds, (2 - p) / period, with the load the engine actually measured.

PREDICTIONS, written before the first run:
  P1  the analytic break-even is HIGHER than the empirical one at u = 0.5 (the model is too pessimistic), which would explain why the gate skips prefetches that pay;
  P2  the model overstates the orchestrator's own link load, because it charges one full transfer per epoch while the engine only fetches blocks that are not resident.
If P1 is false (the analytic value is not higher), the "model too pessimistic" explanation for the residual gap is wrong and has to be dropped.

RESULT OF THE FIRST RUN (kept here so the record is honest): P1 CONFIRMED (analytic 0.71 vs empirical 0.28 mean / 0.33 P99 at u = 0.5). P2 REJECTED: the engine's own link load
(0.42-0.64) is HIGHER than the model's (2 - p) / period (0.34-0.59), so the model does not overstate it.
P3, ADDED AFTER SEEING THOSE NUMBERS (a post-hoc hypothesis, not a prediction): the model predicts the stall of ONE epoch in isolation, while in the engine a stall also delays every
later request that queues behind it (serving-queue amplification). If so, the empirical break-even measured on mean STALL (what the model actually predicts) should be much closer
to the analytic value than the one measured on latency. If it is not closer, amplification is not the explanation.

Seeds 100-119 (tuning seeds, not the benchmark seeds). SIMULATED, assumed tier parameters.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from orchestrator.bench import mean_ci  # noqa: E402
from orchestrator.engine import Config, Engine  # noqa: E402
from orchestrator.policies import AlwaysPrefetch, LRUDemand, _breakeven  # noqa: E402

SEEDS = list(range(100, 120))
FOLLOW = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
LOADS = [0.0, 0.25, 0.5]
GAMMA = 0.02
REF_TX_MS = 8 * (0.001 + 32 * 1024 * 1024 / (64 * 1e9) * 1000)    # a whole session over the DRAM link
PERIOD_MS = 14.0


def crossing(points):
    """Accuracy at which the (increasing-accuracy) difference series first goes from > 0 to <= 0, by linear interpolation; None if it never does, 0.0 if it never is positive."""
    pts = sorted(points)
    if pts[0][1] <= 0:
        return 0.0
    for (a0, d0), (a1, d1) in zip(pts, pts[1:]):
        if d0 > 0 >= d1:
            return a0 + (a1 - a0) * d0 / (d0 - d1)
    return None


def main() -> None:
    out = {"experiment": "H17 break-even vs engine", "evidence_class": "simulated", "seeds": SEEDS, "gamma": GAMMA, "loads": {}}
    lead = period = round(PERIOD_MS / REF_TX_MS * 4) / 4
    for u in LOADS:
        rows = []
        print(f"\nbackground load u = {u}   (lead = period = {lead} transfer times)")
        print("  follow  accuracy | mean(always)-mean(lru)   P99(always)-P99(lru)  | own link load: engine  model")
        for f in FOLLOW:
            sc = f"agentic_loop@{f}"
            bg = {"DRAM": u} if u else {}
            lru = [Engine(Config(scenario=sc, seed=s, bg_util=dict(bg)), LRUDemand()).run() for s in SEEDS]
            alw = [Engine(Config(scenario=sc, seed=s, bg_util=dict(bg)), AlwaysPrefetch()).run() for s in SEEDS]
            acc = mean_ci([r["predictor_accuracy"] for r in alw])[0]
            dm, cim = mean_ci([a["mean_latency_ms"] - b["mean_latency_ms"] for a, b in zip(alw, lru)])
            dp, cip = mean_ci([a["p99_ms"] - b["p99_ms"] for a, b in zip(alw, lru)])
            own = mean_ci([sum(r["link_busy_frac"].values()) for r in alw])[0]
            model_own = (2 - acc) / period
            ds, cis = mean_ci([a["mean_stall_ms"] - b["mean_stall_ms"] for a, b in zip(alw, lru)])
            rows.append({"follow": f, "accuracy": acc, "mean_diff_ms": dm, "mean_ci95": cim, "p99_diff_ms": dp, "p99_ci95": cip, "stall_diff_ms": ds, "stall_ci95": cis,
                         "own_load_engine": own, "own_load_model": model_own})
            print(f"  {f:4.1f}   {acc:6.2f}   | {dm:+7.2f} ± {cim:4.2f} ms        {dp:+8.2f} ± {cip:5.2f} ms  |      {own:5.2f}   {model_own:5.2f}")
        analytic = _breakeven(round(u * 20) / 20, GAMMA, lead, period)
        emp_mean = crossing([(r["accuracy"], r["mean_diff_ms"]) for r in rows])
        emp_p99 = crossing([(r["accuracy"], r["p99_diff_ms"]) for r in rows])
        emp_stall = crossing([(r["accuracy"], r["stall_diff_ms"]) for r in rows])
        print(f"  analytic break-even accuracy {analytic}   empirical (mean latency) {emp_mean}   empirical (P99) {emp_p99}   empirical (mean STALL) {emp_stall}")
        out["loads"][str(u)] = {"rows": rows, "analytic_breakeven": analytic, "empirical_breakeven_mean": emp_mean, "empirical_breakeven_p99": emp_p99, "empirical_breakeven_stall": emp_stall, "lead_period_transfer_times": lead}
    with open(os.path.join(ROOT, "experiments", "results", "h17_breakeven_vs_engine.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
