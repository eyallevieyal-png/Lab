# vLLM prefix-cache hit probe (H-HIT)

Script: `experiments/vllm_hit_probe.py` (Python stdlib only, plus this repo's `orchestrator/workload.py`).
Evidence class of any result: `preliminary_hardware` on the GPU used. Not a simulation result, and one seed is not a conclusion.

## Question
Does real vLLM prefix caching under memory pressure behave like the simulator's LRU baseline across the four workloads
(`agentic_loop`, `zipf_iid`, `uniform`, `phase_shift`)? Measured as the per-scenario prefix-cache hit rate.

## Why this script exists
A first T4 run (2026-12-22, Qwen2.5-1.5B) could not answer this, for two reasons:
1. The client read `cached_tokens` as 0 (usage parsing), so per-scenario hit rates were not recorded.
2. The working set (16 sessions x 2048 tokens, about 0.9 GiB of KV) was far smaller than the KV pool, so nearly every request hits under any policy.

This script (1) reads the hit rate from the server's own Prometheus counters, as a delta around each scenario, and
(2) refuses to run unless working set > pool, i.e. unless eviction actually happens.

## Run (instructions for an agent or a human)
1. Start a vLLM server with a deliberately small KV pool. A block holds 16 tokens, so a 2048-token prefix is 128 blocks.
   Example: 16 sessions need 2048 blocks; give the server 1032 (about 8 sessions plus headroom):
   `vllm serve <model> --served-model-name m --enable-prefix-caching --num-gpu-blocks-override 1032 --max-model-len 4096`
2. From the repo root:
   `python experiments/vllm_hit_probe.py --base http://localhost:8000 --model m --pool-blocks 1032 --sessions 16 --requests 200 --seed 0 --out hit_probe.json`
   - `--base` is the server root WITHOUT `/v1` (a `/v1` there caused a 404 before).
   - `--pool-blocks` must equal the value given to the server. If the working set is not larger, the script exits with an explanation.
3. Repeat for seeds 0 to 4 and report the spread. Record GPU model, driver, vLLM version and the exact server command.
4. Do not publish a result as H100 evidence unless it ran on an H100.

## Output
`hit_probe.json`: per scenario `server_hit_rate` (primary), `server_queries`, `server_hits`, `client_cached_over_prompt`
(cross-check, may be 0 or None if the server does not return it), and a latency proxy
(`max_tokens=1`, so end-to-end latency, not a true TTFT split). Compare `server_hit_rate` with the simulator's LRU hit rate for the same
scenario and pool-to-working-set ratio.

## Known limits
- Not yet run against a live server at the time of writing; only syntax and the pool guard were tested.
- Prompts are random token ids, so they are not natural text; this isolates cache behaviour but not quality.
- vLLM's eviction is its own policy; this probe measures it, it does not compare policies.
