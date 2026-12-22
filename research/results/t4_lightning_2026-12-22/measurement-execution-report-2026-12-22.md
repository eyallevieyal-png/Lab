# Measurement execution report — 2026-12-21/22

For Claude to save in the Lab project. Executor: Muse. Planner: Claude (plan v1, v2).
Label for all GPU numbers below: `preliminary_hardware` on Tesla T4. **Not H100 evidence.**

## What was planned vs what ran

Plan v2: P0 prep on free CPU, P1 A100 2h, P2 H100 up to 1.5h, on Lightning AI
free credits (15.00), no credit card (Eyal's boundary).

What actually happened:
- P0 completed 2026-12-21 evening on free CPU Studio `scratch-studio-devbox`:
  Lab cloned (make_trace verified: agentic_loop, zipf_iid, uniform, phase_shift),
  .venv Python 3.12.13, vllm 0.35.0, torch 2.14.0+cu130, httpx, numpy,
  NousResearch/Meta-Llama-3.1-8B-Instruct downloaded (~15 GB),
  scripts written and syntax-checked: link_bench, client, hit_miss_ttft,
  run_traces, roofline, sim_replay, report, run_phase.sh.
- A100 request stuck ~90 min, H100 request stuck ~20 min. Root cause found via
  L40S dialog: "Free tier verification required: Lightning requires users on the
  free tier to verify a payment method before running on all GPUs other than T4."
- Credit ledger: 15.00 start; -1.00 A100 cross-cloud transfer attempt;
  -1.00 H100 transfer attempt; balance 13.00. No GPU billing, no card added.
- Real credit rates (tooltip, not panel $): A100 5.68 credits/h,
  H100 12.34 credits/h, L40S 3.54, T4 0.55. Plan v2 hours were therefore wrong
  even if the gate had not existed: 13 credits ≈ 1.05 h H100.
- Eyal chose T4-only without card. T4 phase ran 2026-12-22 ~06:23-06:56 IST,
  cost 0.32 credits, final balance 12.68. Studio returned to free CPU.

## T4 environment

Tesla T4, 15360 MiB, driver 595.91.07, capability 7.5, Python 3.12.13,
torch 2.14.0+cu130, vLLM 0.35.0. PCIe idle Gen1 x8; under GEMM load Gen3 x8
consistent (nvidia-smi max Gen3 x16). SM 915-990 MHz, 31-39C, 67.5-72.2W.
Serial/UUID filtered from env captures.

## Results

### Link (link_bench.py, pinned, session 256 MiB, 30 reps)
- H2D median 6.262 GB/s (max 6.267); D2H median 6.600 GB/s (max 6.603).
- Sweep 512 MiB-1 GiB consistent: H2D ~6.27, D2H ~6.60-6.62 GB/s.
- Concurrent H2D aggregate: 1 stream 6.237, 2 streams 6.248, 4 streams
  6.244 GB/s. Link is the ceiling; streams do not help.
- GEMV interference (14336x4096, 300 iters): alone 0.135883 s,
  with 256 MiB H2D 0.144889 s, slowdown 6.63%.
  Above the pre-registered 5% criterion, but on a Gen3 x8 link ~10x narrower
  than the simulator's Gen5 assumption. Does not falsify H-LINK for H100.

### Roofline (T4 peaks assumed 320 GB/s, 65 TFLOPS fp16)
Llama-8B shapes as GEMV proxy (one layer weights reused x32, not full model):
- decode B=1: 15.57 tok/s, 217.38 GB/s, ratio 0.679 (inside [0.55,0.95] band)
- prefill seq512: 1654.98 tok/s, 23.546 TFLOPS, ratio 0.362
- prefill seq1024: 1587.83 tok/s, 23.016 TFLOPS, ratio 0.354
- prefill seq4096: 1316.66 tok/s, 21.206 TFLOPS, ratio 0.326
Qwen2.5-1.5B shapes:
- decode B=1: 65.81 tok/s, 172.44 GB/s, ratio 0.539
- prefill seq512: 8342.76 tok/s, 23.821 TFLOPS, ratio 0.366
- prefill seq4096: 5894.27 tok/s, 26.521 TFLOPS, ratio 0.408

### vLLM hit/miss and traces (labelled deviation)
Llama-3.1-8B bf16 does not fit 16 GB with KV/runtime, so Qwen/Qwen2.5-1.5B-Instruct
fp16, enforce-eager, max-model-len 4096, gpu-memory-utilization 0.85,
prefix caching on. GPU memory during serving 12355 MiB.
- hit_miss_ttft, prefix 2048 tokens, n=10: hit TTFT median 0.04557 s,
  p95 0.05829 s; miss median 0.88870 s, p95 0.89394 s; hit/miss ratio 0.0513.
- run_traces seed 0, 60 requests, warmup 5, sessions 16, prefix 2048,
  max-tokens 32: agentic_loop TTFT median 0.08143 s wall 96.2 s;
  zipf_iid 0.08148 s / 83.0 s; uniform 0.08114 s / 85.0 s;
  phase_shift 0.08259 s / 84.9 s.
- Client parsed cached_tokens as 0 (usage parsing bug). Server metrics:
  prefix_cache queries 584144, hits 520192 (89.05% aggregate, not per-trace).
  H-HIT per-trace verdict therefore NOT established; fix client parsing first.

### Failures fixed during run
Roofline KeyError 'H100' selector; hit_miss 404 from /v1 in base URL;
traces unknown scenario 'short_chat'. Browser moved mid-run; Studio continued
server-side, no double execution.

## Raw data

results_t4_preliminary.tar.gz (43 KB, sha256
26e01ee3e565baf6d842a1160c413642ff5884fd1b1cfe2eaab4365967a96fcf):
env captures (filtered), link_bench.json/log, roofline JSONs/logs/scripts,
hit_miss JSON/log, trace JSONs/log, vllm serve log/metrics, README_T4.txt.

## Lambda research grant application (submitted 2026-12-22)

Official form via lambda.com/research -> form.typeform.com/to/Wn8YWMIj.
No account, no card. All 14 questions filled for Eyal Levi, independent
researcher, Memory Frontier Labs, site memory-frontier-labs.base44.app,
code github.com/eyallevieyal-png/Lab, GitHub and LinkedIn profiles,
Google Scholar left blank. Content: research question (when predicting memory
pressure pays), KV prefetch/eviction gating, data movement, low-bit economics;
simulator defect audit (8 defects); Lean 4 threshold; T4 measurement above;
explicit statement no H100 measurement yet; request up to $5,000 credits,
repeated short H100 sessions over 3-6 months, under 200 GPU-hours
(numeric field entered 100 per form scale, full frame in milestones),
public models, all results public MIT with evidence labels.
Blog co-writing: Yes. Confirmation: "Thank you for your interest!
We will be in touch shortly." No confirmation number.

## Open / next

- H-LINK, H-HIT, H-ROOF on H100 still untested. Options: Lambda grant decision,
  Lightning payment verification by Eyal himself (~1 h H100 on remaining
  12.68 credits), or RunPod deposit.
- Fix run_traces cached_tokens parsing before next run.
- Scripts and model remain in Lightning Studio scratch-studio-devbox on free CPU.
