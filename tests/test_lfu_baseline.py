"""EXP-LFU-001: the LFU baseline policies run, do not prefetch when they should not, and are deterministic."""
import importlib.util
import os

from orchestrator.engine import Config, run_one

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("lfu_baseline", os.path.join(ROOT, "experiments", "lfu_baseline.py"))
lfu = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lfu)
lfu.register()

SMALL = dict(requests=600, warmup=50)


def test_lfu_decayed_never_prefetches():
    r = run_one(Config(scenario="zipf_iid", seed=1, **SMALL), "lfu_decayed")
    assert r["wasted_prefetch_gib"] == 0.0


def test_lfu_is_deterministic():
    a = run_one(Config(scenario="zipf_iid", seed=2, **SMALL), "lfu_decayed")
    b = run_one(Config(scenario="zipf_iid", seed=2, **SMALL), "lfu_decayed")
    assert a == b


def test_lfu_keeps_more_of_a_skewed_workload_in_hbm_than_lru():
    # popularity skew is exactly what frequency-based eviction exploits (mean over a few seeds, not a single run)
    hit = {p: sum(run_one(Config(scenario="zipf_iid", seed=s, **SMALL), p)["hbm_block_hit_rate"] for s in range(3)) / 3 for p in ("lru_demand", "lfu_decayed")}
    assert hit["lfu_decayed"] > hit["lru_demand"]
