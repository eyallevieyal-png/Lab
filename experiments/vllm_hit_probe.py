"""Per-scenario prefix-cache hit rate against a running vLLM server (H-HIT probe).

Fixes two problems of the 2026-12-22 T4 run (see research/results/t4_lightning_2026-12-22/NOTES.md):
  1. hit rate is taken from the DELTA of the server's own Prometheus counters around each scenario
     (vllm:prefix_cache_hits_total / queries_total), not from client-side usage parsing, which returned 0;
     the client-side cached_tokens (usage.prompt_tokens_details) is recorded only as a cross-check.
  2. the KV pool must be smaller than the working set, otherwise every policy hits ~100%.
     The script refuses to run unless sessions * prefix_blocks > pool_blocks (pass --pool-blocks).

Start the server with a constrained pool, e.g. 8 sessions' worth of 2048-token prefixes (block size 16 -> 128 blocks each):
  vllm serve <model> --enable-prefix-caching --num-gpu-blocks-override 1032 --max-model-len 4096 ...
Run (stdlib only):
  python experiments/vllm_hit_probe.py --base http://localhost:8000 --model <served-name> --pool-blocks 1032 \
      --sessions 16 --requests 200 --seed 0 --out hit_probe.json
Prompts are token-id lists (no tokenizer needed); each session has a distinct random prefix.
Label any result: preliminary_hardware on the GPU used. One seed is not a conclusion.
"""
import argparse, json, random, re, sys, time, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orchestrator.workload import make_trace, SCENARIOS  # noqa: E402


def post(url, body):
    r = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=300) as f:
        return json.load(f)


def counters(base):
    txt = urllib.request.urlopen(base + "/metrics", timeout=30).read().decode()
    out = {}
    for name in ("prefix_cache_queries_total", "prefix_cache_hits_total"):
        m = re.findall(rf"^vllm:{name}\{{[^}}]*\}}\s+([0-9.eE+]+)", txt, re.M)
        out[name] = sum(float(x) for x in m)
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--base", default="http://localhost:8000", help="server root, WITHOUT /v1")
    a.add_argument("--model", required=True)
    a.add_argument("--pool-blocks", type=int, required=True, help="value given to --num-gpu-blocks-override")
    a.add_argument("--block-size", type=int, default=16)
    a.add_argument("--sessions", type=int, default=16)
    a.add_argument("--prefix-tokens", type=int, default=2048)
    a.add_argument("--suffix-tokens", type=int, default=32)
    a.add_argument("--requests", type=int, default=200)
    a.add_argument("--warmup", type=int, default=10)
    a.add_argument("--seed", type=int, default=0)
    a.add_argument("--vocab-low", type=int, default=1000)
    a.add_argument("--vocab-high", type=int, default=50000)
    a.add_argument("--scenarios", default=",".join(SCENARIOS))
    a.add_argument("--out", default="hit_probe.json")
    a = a.parse_args()

    need = a.sessions * (a.prefix_tokens // a.block_size)
    if need <= a.pool_blocks:
        sys.exit(f"working set {need} blocks <= pool {a.pool_blocks}: no eviction pressure, result would be uninformative. "
                 f"Raise --sessions or lower --num-gpu-blocks-override.")
    rng = random.Random(f"prefix|{a.seed}")
    prefixes = [[rng.randrange(a.vocab_low, a.vocab_high) for _ in range(a.prefix_tokens)] for _ in range(a.sessions)]
    results = {"args": vars(a), "working_set_blocks": need, "scenarios": {}}
    for sc in a.scenarios.split(","):
        trace = make_trace(sc, a.sessions, a.requests + a.warmup, a.seed)
        def one(i, s):
            suffix = [rng.randrange(a.vocab_low, a.vocab_high) for _ in range(a.suffix_tokens)]
            t0 = time.time()
            r = post(a.base + "/v1/completions", {"model": a.model, "prompt": prefixes[s] + suffix, "max_tokens": 1, "temperature": 0})
            u = r.get("usage", {})
            return time.time() - t0, u.get("prompt_tokens", 0), (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0
        for i, s in enumerate(trace[:a.warmup]):
            one(i, s)
        c0 = counters(a.base)
        lat, pt, ct = [], 0, 0
        for i, s in enumerate(trace[a.warmup:]):
            dt, p, c = one(i, s)
            lat.append(dt); pt += p; ct += c
        c1 = counters(a.base)
        dq = c1["prefix_cache_queries_total"] - c0["prefix_cache_queries_total"]
        dh = c1["prefix_cache_hits_total"] - c0["prefix_cache_hits_total"]
        lat.sort()
        results["scenarios"][sc] = {
            "server_hit_rate": dh / dq if dq else None, "server_queries": dq, "server_hits": dh,
            "client_cached_over_prompt": ct / pt if pt else None,
            "ttft_proxy_median_s": lat[len(lat) // 2], "ttft_proxy_p95_s": lat[int(len(lat) * 0.95) - 1], "n": len(lat)}
        print(sc, results["scenarios"][sc], flush=True)
    Path(a.out).write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
