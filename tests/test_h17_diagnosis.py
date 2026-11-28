import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "experiments"))

from experiments.h17_breakeven_vs_engine import crossing  # noqa: E402
from experiments.h17_model_variants import breakeven, stall  # noqa: E402
from src.kv_prefetch import analytic_breakeven  # noqa: E402


def test_crossing_interpolates_and_handles_edges():
    assert crossing([(0.2, 4.0), (0.4, 0.0), (0.6, -4.0)]) == 0.4
    assert abs(crossing([(0.2, 2.0), (0.4, -2.0)]) - 0.3) < 1e-9
    assert crossing([(0.2, -1.0), (0.4, -2.0)]) == 0.0           # prefetching never hurts
    assert crossing([(0.2, 3.0), (0.4, 2.0)]) is None             # it never pays within the grid


def test_model_variant_a_matches_the_library_function_the_gate_uses():
    for u in (0.0, 0.25, 0.5):
        a = breakeven(u, 3.25, 3.25, own_queues=True)
        b = analytic_breakeven(u, 0.02, 3.25, 3.25)
        assert abs(a - b) < 2e-4


def test_background_only_wait_gives_a_lower_threshold_than_the_model_with_own_load():
    for u in (0.0, 0.25, 0.5):
        assert breakeven(u, 3.25, 3.25, own_queues=False) < breakeven(u, 3.25, 3.25, own_queues=True)
    assert stall(0.5, 1.0, 3.25, 3.25, own_queues=False) < 0          # a perfect predictor always pays when there is lead time
