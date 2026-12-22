#!/usr/bin/env python3
"""gpu_full_check.py - one-file GPU measurement for Memory Frontier Labs (https://github.com/eyallevieyal-png/Lab, MIT).

Run:   python3 gpu_full_check.py            (full run, about 30-60 min incl. one-time model download)
       python3 gpu_full_check.py --quick    (link + roofline only, about 5 min, no model, no vLLM)

It measures, on whatever NVIDIA GPU it finds (H100, H200, A100, ...):
  A. link:      pinned host<->GPU copy bandwidth (the simulator assumes PCIe Gen5, 64 GB/s), and slowdown of compute while copying
  B. roofline:  achieved memory bandwidth (decode-like matvec) and TFLOPS (prefill-like GEMM), batch/sequence sweep
  C. vLLM:      prefix-cache hit rate per workload under a deliberately small KV pool, and TTFT of cache hit vs miss

What it touches: creates ./gpu_check_work/ (venv, logs, results). Installs vllm into that venv with pip (unless vllm+torch are
already importable). Downloads one public model from Hugging Face (default Qwen/Qwen2.5-7B-Instruct, about 15 GB). No sudo, no
credentials, nothing is uploaded anywhere. Serial numbers/UUIDs/hostnames are not recorded.
Output: ./gpu_check_work/RESULTS.md (summary) and gpu_check_results_<gpu>_<date>.tar.gz - send that archive back.

Honesty: this script has NOT been run on a GPU by its author when written. Failed phases are recorded, not hidden; a partial result is fine.
Results are labelled preliminary_hardware on the GPU named in the report.
"""
import argparse, hashlib, json, os, random, re, shutil, subprocess, sys, tarfile, textwrap, time, urllib.request
from pathlib import Path

WORK = Path("gpu_check_work")
SCENARIOS = ("agentic_loop", "zipf_iid", "uniform", "phase_shift")

# --- copy of orchestrator/workload.py:make_trace (same RNG seeding, so traces equal the simulator's) -------------------------------
def make_trace(scenario, n_sessions, n_requests, seed):
    rng = random.Random(f"trace|{scenario}|{seed}")
    p_follow = 0.85
    if scenario == "agentic_loop":
        order = list(range(n_sessions)); rng.shuffle(order)
        succ = {order[i]: order[(i + 1) % n_sessions] for i in range(n_sessions)}
        s, out = rng.randrange(n_sessions), []
        for _ in range(n_requests):
            out.append(s)
            s = succ[s] if rng.random() < p_follow else rng.randrange(n_sessions)
        return out
    if scenario == "zipf_iid":
        w = [1.0 / (k + 1) ** 1.1 for k in range(n_sessions)]
        ids = list(range(n_sessions)); rng.shuffle(ids)
        return rng.choices(ids, weights=w, k=n_requests)
    if scenario == "uniform":
        return [rng.randrange(n_sessions) for _ in range(n_requests)]
    if scenario == "phase_shift":
        out, ws = [], []
        for i in range(n_requests):
            if i % 250 == 0:
                ws = rng.sample(range(n_sessions), 10)
            out.append(rng.choice(ws))
        return out
    raise ValueError(scenario)

# --- GPU-side code, executed with the venv python (needs torch) ------------------------------------------------------------------
TORCH_LINK = r'''
import json, os, subprocess, statistics, sys, torch
dev = torch.device("cuda")
out = {"device": torch.cuda.get_device_name(0), "capability": list(torch.cuda.get_device_capability(0)), "torch": torch.__version__}
def ev_time(fn, reps):
    ts = []
    for _ in range(reps):
        a, b = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
        a.record(); fn(); b.record(); torch.cuda.synchronize(); ts.append(a.elapsed_time(b) / 1000)
    return ts
# keep the GPU busy so nvidia-smi shows the load-time PCIe generation (idle links downshift)
x = torch.randn(8192, 8192, device=dev, dtype=torch.float16)
for _ in range(400): y = x @ x
q = subprocess.run(["nvidia-smi", "-i", os.environ["GPU_INDEX"], "--query-gpu=name,driver_version,memory.total,pcie.link.gen.current,pcie.link.gen.max,pcie.link.width.current,pcie.link.width.max,clocks.sm,clocks.max.sm,power.limit", "--format=csv"], capture_output=True, text=True).stdout
out["nvidia_smi_under_load"] = q
torch.cuda.synchronize()
res = {}
for mib in (64, 256, 1024):
    n = mib * 1024 * 1024
    host = torch.empty(n, dtype=torch.uint8).pin_memory(); d = torch.empty(n, dtype=torch.uint8, device=dev)
    for name, fn in (("h2d", lambda: d.copy_(host, non_blocking=True)), ("d2h", lambda: host.copy_(d, non_blocking=True))):
        ev_time(fn, 3)
        ts = ev_time(fn, 30)
        bw = sorted(n / t / 1e9 for t in ts)
        res[f"{name}_{mib}MiB"] = {"median_GBps": statistics.median(bw), "min_GBps": bw[0], "max_GBps": bw[-1]}
    del host, d
out["copy"] = res
# compute slowdown while a 256 MiB H2D copy runs on another stream
W = torch.randn(14336, 4096, device=dev, dtype=torch.float16); v = torch.randn(4096, device=dev, dtype=torch.float16)
def gemv():
    for _ in range(300): torch.mv(W, v)
n = 256 * 1024 * 1024
host = torch.empty(n, dtype=torch.uint8).pin_memory(); d = torch.empty(n, dtype=torch.uint8, device=dev)
alone = statistics.median(ev_time(gemv, 5))
s2 = torch.cuda.Stream()
def both():
    with torch.cuda.stream(s2):
        for _ in range(20): d.copy_(host, non_blocking=True)
    gemv()
with_copy = statistics.median(ev_time(both, 5))
# the copy stream may outlast gemv; this slightly UNDERestimates interference if gemv finishes first, never overestimates
out["interference"] = {"gemv_alone_s": alone, "gemv_with_h2d_s": with_copy, "slowdown_pct": (with_copy / alone - 1) * 100}
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps(out["copy"], indent=1)); print(out["interference"])
'''

TORCH_ROOF = r'''
import json, sys, torch
dev = torch.device("cuda")
def t_ms(fn, reps=20):
    for _ in range(5): fn()
    torch.cuda.synchronize(); a, b = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
    a.record()
    for _ in range(reps): fn()
    b.record(); torch.cuda.synchronize(); return a.elapsed_time(b) / reps / 1000
out = {"device": torch.cuda.get_device_name(0)}
# decode-like: read many distinct weight matrices once per step (total >> L2), batch 1 matvec. Llama-8B MLP shape 14336x4096.
Ws = [torch.randn(14336, 4096, device=dev, dtype=torch.float16) for _ in range(12)]   # about 1.4 GB
v = torch.randn(4096, device=dev, dtype=torch.float16)
def step():
    for W in Ws: torch.mv(W, v)
t = t_ms(step); nbytes = sum(W.numel() * 2 for W in Ws)
out["decode_matvec_B1"] = {"seconds_per_step": t, "GBps": nbytes / t / 1e9}
del Ws
# batch sweep: (B x 4096) @ (4096 x 14336); time per step stays flat while memory-bound, then grows once compute-bound
W = torch.randn(4096, 14336, device=dev, dtype=torch.float16); sweep = {}
for B in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096):
    X = torch.randn(B, 4096, device=dev, dtype=torch.float16)
    t = t_ms(lambda: X @ W); sweep[B] = {"ms": t * 1e3, "TFLOPS": 2 * B * 4096 * 14336 / t / 1e12}
out["gemm_batch_sweep"] = sweep
best = max(s["TFLOPS"] for s in sweep.values()); out["best_TFLOPS_fp16"] = best
out["knee_tokens_80pct_of_best"] = next(B for B, s in sweep.items() if s["TFLOPS"] >= 0.8 * best)
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps({"decode": out["decode_matvec_B1"], "best_TFLOPS": best, "knee": out["knee_tokens_80pct_of_best"]}, indent=1))
'''

# --- helpers -----------------------------------------------------------------------------------------------------------------------
def log(msg):
    line = time.strftime("%H:%M:%S ") + msg
    print(line, flush=True)
    with open(WORK / "run.log", "a") as f: f.write(line + "\n")

def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)

def env_capture(idx):
    q = run(["nvidia-smi", "-i", idx, "--query-gpu=name,driver_version,memory.total,pcie.link.gen.current,pcie.link.gen.max,pcie.link.width.current,pcie.link.width.max,clocks.sm,clocks.max.sm,power.limit,compute_cap", "--format=csv"])
    if q.returncode != 0:
        q = run(["nvidia-smi", "-i", idx, "--query-gpu=name,driver_version,memory.total,pcie.link.gen.max,pcie.link.width.max", "--format=csv"])
    topo = run(["nvidia-smi", "topo", "-m"]).stdout
    cpu = ""
    if Path("/proc/cpuinfo").exists():
        m = re.search(r"model name\s*:\s*(.*)", Path("/proc/cpuinfo").read_text()); cpu = m.group(1) if m else ""
    info = {"nvidia_smi": q.stdout.strip() or q.stderr.strip(), "topo": topo.strip(), "cpu": cpu, "python": sys.version.split()[0],
            "platform": sys.platform, "date": time.strftime("%Y-%m-%d %H:%M %Z")}
    (WORK / "env.json").write_text(json.dumps(info, indent=1))
    return info

def pick_gpu(want, force):
    """Use exactly one GPU and never touch a busy one: on a shared machine other people's jobs matter more than this benchmark."""
    q = run(["nvidia-smi", "--query-gpu=index,memory.used,utilization.gpu", "--format=csv,noheader,nounits"])
    rows = [tuple(int(float(x)) for x in l.split(",")) for l in q.stdout.strip().splitlines() if l.strip()]
    idle = [i for i, mem, ut in rows if mem < 1000 and ut < 5]
    log(f"GPUs (index, MiB used, util %): {rows}; idle: {idle}")
    if want is not None:
        if want not in idle and not force: sys.exit(f"GPU {want} is not idle (used MiB/util above). Pick an idle one, or pass --force-busy if you are sure nobody uses it.")
        return str(want)
    if not idle: sys.exit("No idle GPU found. Reserve one (e.g. via the scheduler) or pass --gpu N --force-busy if you are sure.")
    return str(idle[0])

def gpu_slug(info):
    m = re.search(r"\n([^,\n]+),", info["nvidia_smi"])
    return re.sub(r"[^A-Za-z0-9]+", "_", m.group(1)).strip("_") if m else "gpu"

def ensure_venv(skip_install):
    # reuse current python if torch+vllm are importable
    if run([sys.executable, "-c", "import torch, vllm"]).returncode == 0:
        log("torch+vllm already importable: using current python"); return sys.executable
    vpy = WORK / "venv" / "bin" / "python"
    if not vpy.exists():
        if skip_install: return None
        log("creating venv"); r = run([sys.executable, "-m", "venv", str(WORK / "venv")])
        if r.returncode: log("venv failed: " + r.stderr[-500:]); return None
    if run([str(vpy), "-c", "import torch, vllm"]).returncode != 0:
        if skip_install: return None
        log("pip install vllm (this pulls torch; can take 5-15 min)")
        r = run([str(vpy), "-m", "pip", "install", "-q", "vllm", "httpx"])
        (WORK / "pip_install.log").write_text(r.stdout + r.stderr)
        if r.returncode: log("pip install failed, see pip_install.log"); return None
    return str(vpy)

def torch_phase(py, name, code, timeout=900):
    script = WORK / f"{name}.py"; script.write_text(code); out = WORK / f"{name}.json"
    log(f"phase {name}: start")
    r = run([py, str(script), str(out)], timeout=timeout)
    (WORK / f"{name}.log").write_text(r.stdout + "\n" + r.stderr)
    if r.returncode: log(f"phase {name}: FAILED (see {name}.log): " + r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "no stderr"); return None
    log(f"phase {name}: done"); return json.loads(out.read_text())

def post(url, body, timeout=600):
    rq = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(rq, timeout=timeout) as f: return json.load(f)

def counters(base):
    txt = urllib.request.urlopen(base + "/metrics", timeout=30).read().decode()
    out = {}
    for name in ("prefix_cache_queries_total", "prefix_cache_hits_total"):
        out[name] = sum(float(x) for x in re.findall(rf"^vllm:{name}\{{[^}}]*\}}\s+([0-9.eE+]+)", txt, re.M))
    return out

def vllm_phase(py, a):
    port = 8123; base = f"http://127.0.0.1:{port}"
    need = a.sessions * (a.prefix_tokens // 16)
    cmd = [py, "-m", "vllm.entrypoints.openai.api_server", "--model", a.model, "--served-model-name", "m", "--port", str(port),
           "--enable-prefix-caching", "--num-gpu-blocks-override", str(a.pool_blocks), "--max-model-len", "4096",
           "--gpu-memory-utilization", "0.85"]
    (WORK / "vllm_cmd.txt").write_text(" ".join(cmd))
    logf = open(WORK / "vllm_serve.log", "w")
    log(f"vllm: starting server (model download on first run); pool={a.pool_blocks} blocks, working set={need} blocks")
    proc = subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT)
    try:
        t0 = time.time()
        while True:
            if proc.poll() is not None: log("vllm: server exited early, see vllm_serve.log"); return None
            try:
                urllib.request.urlopen(base + "/health", timeout=3); break
            except Exception:
                if time.time() - t0 > 1800: log("vllm: server not ready after 30 min"); return None
                time.sleep(5)
        log("vllm: server ready")
        rng = random.Random("prefix|0")
        lo, hi = 1000, 50000
        prefixes = [[rng.randrange(lo, hi) for _ in range(a.prefix_tokens)] for _ in range(a.sessions)]
        def one(tokens):
            t = time.time(); r = post(base + "/v1/completions", {"model": "m", "prompt": tokens, "max_tokens": 1, "temperature": 0})
            u = r.get("usage", {}); return time.time() - t, (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0, u.get("prompt_tokens", 0)
        res = {"pool_blocks": a.pool_blocks, "working_set_blocks": need, "model": a.model, "scenarios": {}}
        # hit vs miss latency (max_tokens=1, so latency = TTFT + one decode step)
        hit, miss = [], []
        base_prompt = [rng.randrange(lo, hi) for _ in range(a.prefix_tokens)]
        one(base_prompt)
        for _ in range(20):
            hit.append(one(base_prompt + [rng.randrange(lo, hi) for _ in range(32)])[0])
            miss.append(one([rng.randrange(lo, hi) for _ in range(a.prefix_tokens + 32)])[0])
        hit.sort(); miss.sort()
        res["hit_vs_miss_s"] = {"hit_median": hit[len(hit)//2], "miss_median": miss[len(miss)//2], "ratio": hit[len(hit)//2] / miss[len(miss)//2]}
        log(f"vllm: hit/miss {res['hit_vs_miss_s']}")
        for sc in SCENARIOS:
            per_seed = []
            for seed in range(a.seeds):
                trace = make_trace(sc, a.sessions, a.requests + 10, seed)
                for s in trace[:10]: one(prefixes[s] + [rng.randrange(lo, hi) for _ in range(32)])
                c0 = counters(base); lat = []; ct = pt = 0
                for s in trace[10:]:
                    dt, c, p = one(prefixes[s] + [rng.randrange(lo, hi) for _ in range(32)]); lat.append(dt); ct += c; pt += p
                c1 = counters(base); lat.sort()
                dq = c1["prefix_cache_queries_total"] - c0["prefix_cache_queries_total"]; dh = c1["prefix_cache_hits_total"] - c0["prefix_cache_hits_total"]
                per_seed.append({"seed": seed, "server_hit_rate": dh / dq if dq else None, "client_cached_over_prompt": ct / pt if pt else None,
                                 "latency_median_s": lat[len(lat)//2], "latency_p95_s": lat[int(len(lat) * .95) - 1]})
            rates = [p["server_hit_rate"] for p in per_seed if p["server_hit_rate"] is not None]
            res["scenarios"][sc] = {"per_seed": per_seed, "mean_hit_rate": sum(rates)/len(rates) if rates else None, "min": min(rates) if rates else None, "max": max(rates) if rates else None}
            log(f"vllm: {sc} mean hit rate {res['scenarios'][sc]['mean_hit_rate']}")
        (WORK / "vllm_probe.json").write_text(json.dumps(res, indent=1))
        return res
    except Exception as e:
        log(f"vllm: phase failed: {type(e).__name__}: {e}"); return None
    finally:
        proc.terminate()
        try: proc.wait(30)
        except Exception: proc.kill()
        logf.close()

def fmt(x, nd=2):
    return "n/a" if x is None else f"{x:.{nd}f}"

def write_report(info, link, roof, vl, a):
    L = ["# GPU full check results", "", "Evidence class: `preliminary_hardware` on the GPU below. One machine, one session, not a vendor spec.", "",
         "## Environment", "```", info["nvidia_smi"], "CPU: " + info["cpu"], "Date: " + info["date"], "```", ""]
    L += ["## A. Link"]
    if link:
        L += ["Under-load nvidia-smi:", "```", link["nvidia_smi_under_load"].strip(), "```", "| copy | median GB/s | min | max |", "|---|---|---|---|"]
        for k, v in link["copy"].items(): L.append(f"| {k} | {fmt(v['median_GBps'])} | {fmt(v['min_GBps'])} | {fmt(v['max_GBps'])} |")
        L += ["", f"Compute slowdown during a concurrent H2D copy: {fmt(link['interference']['slowdown_pct'])} % (pre-registered criterion: under 5 %).",
              "Simulator assumes PCIe Gen5 = 64 GB/s; compare the 256 MiB H2D median to that (the original H-LINK criterion was 38.4 GB/s, i.e. 0.6 x 64)."]
    else: L.append("FAILED, see link.log")
    L += ["", "## B. Roofline"]
    if roof:
        L += [f"Decode-like matvec (B=1): {fmt(roof['decode_matvec_B1']['GBps'], 0)} GB/s achieved.", f"Best fp16 GEMM: {fmt(roof['best_TFLOPS_fp16'], 0)} TFLOPS. Knee (80 % of best) at about {roof['knee_tokens_80pct_of_best']} tokens.",
              "Compare with the vendor spec sheet for the exact SKU (not in this script, to avoid unverified numbers).", "", "| tokens | ms | TFLOPS |", "|---|---|---|"]
        for B, s in roof["gemm_batch_sweep"].items(): L.append(f"| {B} | {fmt(s['ms'], 3)} | {fmt(s['TFLOPS'], 1)} |")
    else: L.append("FAILED, see roofline.log")
    L += ["", "## C. vLLM prefix cache under a small KV pool"]
    if vl:
        L += [f"Model {vl['model']}; pool {vl['pool_blocks']} blocks vs working set {vl['working_set_blocks']} blocks (eviction is forced).",
              f"Hit vs miss latency (2048-token prefix): hit {fmt(vl['hit_vs_miss_s']['hit_median'], 4)} s, miss {fmt(vl['hit_vs_miss_s']['miss_median'], 4)} s, ratio {fmt(vl['hit_vs_miss_s']['ratio'], 3)}.",
              "", "| scenario | mean hit rate | min | max (over seeds) |", "|---|---|---|---|"]
        for sc, s in vl["scenarios"].items(): L.append(f"| {sc} | {fmt(s['mean_hit_rate'], 3)} | {fmt(s['min'], 3)} | {fmt(s['max'], 3)} |")
    else: L.append("Not run or FAILED (see vllm_serve.log, run.log).")
    L += ["", "## Run log", "```", (WORK / "run.log").read_text(), "```"]
    (WORK / "RESULTS.md").write_text("\n".join(L))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="link + roofline only (no vLLM, no model download)")
    ap.add_argument("--no-install", action="store_true", help="do not pip install; use what is available")
    ap.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct")
    ap.add_argument("--sessions", type=int, default=16); ap.add_argument("--prefix-tokens", type=int, default=2048)
    ap.add_argument("--pool-blocks", type=int, default=1032); ap.add_argument("--requests", type=int, default=200); ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--gpu", type=int, default=None, help="GPU index to use (default: first idle GPU; only ONE GPU is ever used)")
    ap.add_argument("--force-busy", action="store_true", help="allow a GPU that is not idle (results will be noisy and may disturb other jobs)")
    ap.add_argument("--selftest", action="store_true", help="check trace generator and metric parsing only; needs no GPU")
    a = ap.parse_args()
    if a.selftest:
        assert all(len(make_trace(s, 16, 50, 0)) == 50 for s in SCENARIOS)
        assert make_trace("zipf_iid", 16, 50, 0) == make_trace("zipf_iid", 16, 50, 0)
        sample = 'vllm:prefix_cache_hits_total{engine="0",model_name="m"} 12.0\nvllm:prefix_cache_queries_total{engine="0",model_name="m"} 20.0\n'
        assert float(re.findall(r"^vllm:prefix_cache_hits_total\{[^}]*\}\s+([0-9.eE+]+)", sample, re.M)[0]) == 12.0
        print("selftest ok"); return
    if a.sessions * (a.prefix_tokens // 16) <= a.pool_blocks: sys.exit("working set must exceed pool-blocks")
    if shutil.which("nvidia-smi") is None: sys.exit("nvidia-smi not found: this needs an NVIDIA GPU machine with drivers")
    WORK.mkdir(exist_ok=True); (WORK / "run.log").write_text("")
    idx = pick_gpu(a.gpu, a.force_busy)
    os.environ["CUDA_VISIBLE_DEVICES"] = idx; os.environ["GPU_INDEX"] = idx
    info = env_capture(idx); log("GPU: " + info["nvidia_smi"].replace("\n", " | "))
    py = ensure_venv(a.no_install)
    link = roof = vl = None
    if py is None: log("no usable python environment with torch; link/roofline/vLLM skipped")
    else:
        link = torch_phase(py, "link", TORCH_LINK); roof = torch_phase(py, "roofline", TORCH_ROOF)
        if not a.quick: vl = vllm_phase(py, a)
    write_report(info, link, roof, vl, a)
    slug = f"gpu_check_results_{gpu_slug(info)}_{time.strftime('%Y%m%d')}.tar.gz"
    with tarfile.open(slug, "w:gz") as t:
        for p in WORK.iterdir():
            if p.name != "venv": t.add(p, arcname=f"gpu_check/{p.name}")
    h = hashlib.sha256(Path(slug).read_bytes()).hexdigest()
    print("\n" + (WORK / "RESULTS.md").read_text().split("## Run log")[0]); print(f"\nSend this file back: {slug}\nsha256 {h}")

if __name__ == "__main__":
    main()
