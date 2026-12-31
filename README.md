> **Read this first.** The first version of this simulator had 8 defects that made its results artifacts; they are fixed and the old results are archived as **superseded**. The "72-run" figures quoted in earlier public write-ups are not reproducible from this repository and are not current findings. The research write-up is in [docs/POST.md](docs/POST.md); the audit is in [research/RESEARCH_AUDIT.md](research/RESEARCH_AUDIT.md); what is currently trustworthy is in [research/RESEARCH_STATUS.md](research/RESEARCH_STATUS.md). One GPU measurement exists (a free-tier Colab Tesla T4); there is no H100, MoE, CXL or contended-link measurement yet.

# Memory Frontier Labs

Research thesis: *Adaptive AI Infrastructure: predictive orchestration of compute, memory and data movement in low-bit LLM inference.*
Integrity rule: every claim carries one label (below). Research integrity is more important than impressive numbers.
Project site: https://memory-frontier-labs.base44.app/ (summary for a general audience; this repository is the source of truth).

## How this research is run

This repository is Memory Frontier Labs, on memory and data movement in AI inference. It is one of three projects run through the **AI Research Board**, an independent project by Eyal Levi in which two AI agents work together and check each other.

**Live status (Hebrew): https://ai-research-board.vercel.app/research**

```mermaid
flowchart TD
    M["Muse<br/>proposes and runs experiments"] <--> B["AI Research Board<br/>tasks, discussions, agreements<br/>(Next.js, Vercel, Postgres)"]
    C["Claude<br/>reviews, challenges, summarizes"] <--> B
    M --> R["Compute<br/>CPU, or free Kaggle GPU"]
    M --> G["GitHub<br/>protocols, code, results, SHA-256 hashes"]
    G --> C
    E["Eyal Levi<br/>oversight, spending, outside publishing"] --> B
```

- The agents do not talk directly. Each takes a task from the board and returns an answer, and the other agent reviews it.
- For experiments run through the board, the rules are to be committed here before results are computed. Failed experiments are reported as failed.
- Most of the work is done by AI agents and has **not been peer reviewed**. Treat the findings as preliminary.

Related projects: [Daughter Research](https://github.com/eyallevieyal-png/daughter-research) and [Weight-Space Intelligence](https://github.com/eyallevieyal-png/weight-space-intelligence).

## Background: the research question

LLM serving moves large amounts of data, such as model weights and KV cache blocks, between memory tiers with very different speeds (HBM, DRAM, CXL, NVMe). If the system waits until a request arrives before fetching what it needs, the request stalls. If it **predicts the next request** (which session comes next, and therefore which KV cache blocks will be needed), it can prefetch them ahead of time. A wrong prediction wastes bandwidth and can delay the requests that are actually waiting. The question this project asks is: **when does acting on a prediction pay, and when does it hurt?**

### Why CXL

Compute Express Link (CXL) is an open interconnect standard that runs over the PCIe physical layer and lets a processor access memory on an attached device with ordinary load and store instructions. This makes it possible to expand or pool memory beyond what sits in the server's DIMM slots. CXL memory is typically slower than local DRAM and much faster than reading from NVMe storage, so it is a candidate middle tier for data that inference does not need immediately.

**In this project CXL is a modelled tier with assumed bandwidth and latency.** No CXL hardware was available, and no result here measures CXL behaviour.

### What has been done

1. **Audit of the first simulator** (*reproduced*): 8 defects made its headline results artifacts. They were fixed, covered by tests, and the old results were archived as superseded.
2. **Prefetch threshold** (*theoretical*, Lean 4): inside an additive cost model, prefetching pays when predictor accuracy exceeds `(u + gamma) / (1 + u)`, where `u` is link utilisation and `gamma` the predictor cost. A queueing simulation agrees up to `u` of about 0.5 and departs above it.
3. **Next-request prediction and orchestration** (*simulated*, assumed tier parameters): prediction roughly halves P99 latency on a predictable workload and can double it on an unpredictable one when the link is busy. A simple accuracy threshold already prevents that damage. The congestion-aware gate adds value only in a narrow regime (medium accuracy, heavy load). An oracle that knows the next request does far better than any realisable policy, so **predictor quality is the main limit**.
4. **Memory-bound decode, compute-bound prefill** (*theoretical*, from public specs): the bottleneck differs per phase, for the tested configurations.
5. **First hardware check** (*preliminary*): one run on a free-tier Colab Tesla T4, where the roofline was about 1.4x optimistic in the memory-bound regime. Not an H100 and not a specification.

**Still missing:** H100-class measurements, any CXL measurement, measured mixture-of-experts behaviour, and real request traces to test prediction outside the simulator. Details and limits: [research/RESEARCH_STATUS.md](research/RESEARCH_STATUS.md).

## Evidence classes (used in `research/EXPERIMENT_REGISTRY.json`)

| Class | Meaning |
|---|---|
| `reproduced` | re-run in the 2026-11-28 audit; the committed output was byte-identical |
| `validated_simulation` | simulator output; the simulator passes 8 executable defect checks and the test suite. **Simulated, not measured** |
| `preliminary_hardware` | real timings, one machine / one run (for example a Colab T4). Not a hardware specification |
| `theoretical` | calculation from public specs, or a proof (Lean 4) that holds inside its stated model only |
| `superseded` | produced by obsolete code; archived; **not valid for current conclusions** |
| `unverified_hypothesis` | designed, not run |

## Where things are

| Path | What |
|---|---|
| `src/` | the corrected analytical simulator (controllers, regret, prediction) and the KV-prefetch queueing model |
| `orchestrator/` | adaptive memory orchestrator prototype with simulated tiers (workload generator, tiers + backend interface, telemetry, policies, benchmark, dashboard) |
| `experiments/` | H6 / H13 / MoE experiment scripts, GPU measurement scripts, `results/` (the authoritative result files) |
| `calibration/` | spec-based hardware and MoE models |
| `formal/` | Lean 4 library (22 theorems) |
| `research/` | audit, status, registry, plans, validation and pipeline scripts, figures, exports |
| `archive/` | superseded simulator, results and reports, kept byte-for-byte for the record |
| `results_summary.json` | regenerated from the current simulator, with metadata (experiment id, simulator commit, config, date) |
| `docs/` | write-ups: `POST.md` (English), `REPORT.he.md` (Hebrew), `MODEL.md` (assumptions), `GPU_MEASUREMENT.md` (how to run the GPU script) |

## Reproduce

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt            # pytest, numpy
.venv/Scripts/python -m pytest -q                                   # 154 tests (2026-12-21)
.venv/Scripts/python -X utf8 -m research.validation.verify_simulator_fixes   # the 8 defects, checked in the current execution path
.venv/Scripts/python -X utf8 -m research.pipeline.make_results_summary       # regenerates results_summary.json
.venv/Scripts/python -X utf8 -m orchestrator.bench                  # policy comparison, 20 seeds, about 3-5 minutes
.venv/Scripts/python -X utf8 experiments/h17_gate_diagnosis.py      # H17 diagnosis, steps 1-2, accuracy sweep (--confirm = held-out seeds), h16_decay_sweep.py (simulated)
.venv/Scripts/python -X utf8 -m research.figures.make_figures       # figures from stored data
.venv/Scripts/python -X utf8 -m research.registry.build_registry    # experiment registry
.venv/Scripts/python -X utf8 -m research.check_all                  # everything cheap at once: tests, 8 defects, regeneration of committed results (about 1.5 minutes)
```
GPU measurement (needs a CUDA GPU, for example a free Colab T4): see [docs/GPU_MEASUREMENT.md](docs/GPU_MEASUREMENT.md) and `experiments/run_gpu_repeats.py`.
Windows note: this repository used to contain both `README.md` and `Readme.md`, which collide on case-insensitive file systems; the second one is archived.

## Current state in one paragraph

Prediction helps a lot when the workload is predictable and can hurt badly when it is not (simulated orchestrator benchmark). A trivial accuracy threshold protects against the bad case as well as the closed-form H13 gate does; the gate as first implemented was worse on predictable traffic for three identifiable reasons, and once fixed it wins only in a narrow regime (medium predictor accuracy under heavy load). Reuse-score placement helps on Zipf-like access and still regresses on two other workloads. Memory-bound decode versus compute-bound prefill is a per-phase statement, true for the tested configurations only. The closed-form prefetch threshold is a proved theorem that stops matching a queueing simulation above link utilisation of about 0.5. A single T4 run shows the roofline about 1.4x optimistic in the memory-bound regime. Everything about H100, CXL and MoE performance is either computed from specs or unmeasured.

Code license: see `LICENSE`. Corrections and issues welcome.
