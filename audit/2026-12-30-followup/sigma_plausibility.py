import csv,collections,statistics,random,math,json,pathlib,sys
src=pathlib.Path.home()/"workspace/admission-first-memory-lab/run-2026-12-28/results/heldout_raw.csv"
rows=[r for r in csv.DictReader(open(src)) if r["split"]=="heldout" and r["family"].startswith("F")]
cells=collections.defaultdict(list)
for r in rows: cells[(r["family"],r["config"],r["seed_idx"])].append(r)
print("cells",len(cells),"policies per cell",set(len(v) for v in cells.values()),"hashes per cell",set(len(set(x["trace_sha256"] for x in v)) for v in cells.values()))
policies=sorted(set(r["policy"] for r in rows)); print(policies)
# balanced rates
def balanced(policy, config_sample=None):
 fam_means=[]
 for f in sorted(set(r["family"] for r in rows)):
  configs=config_sample[f] if config_sample else sorted(set(r["config"] for r in rows if r["family"]==f))
  cm=[]
  for c in configs:
   vals=[float(r["adj_rate_c5"]) for r in rows if r["family"]==f and r["config"]==c and r["policy"]==policy]
   cm.append(statistics.mean(vals))
  fam_means.append(statistics.mean(cm))
 return statistics.mean(fam_means)
published={"A4":64.18,"A5":63.94,"A0":63.89,"W-TinyLFU-FW":63.84,"SECONDARY":63.74,"CAND":63.72,"A1(0)":63.58,"A1(+1)":63.42,"TinyLFU-LRU":63.41,"A1(+2)":63.03,"A1(-1)":62.18,"A1(-2)":60.85,"LRU":57.22}
rates={p:balanced(p) for p in published}
for p,v in published.items(): print(p,round(rates[p],2),v,"OK" if round(rates[p],2)==v else "MISMATCH")
claim=["A0","A1(-2)","A1(-1)","A1(0)","A1(+1)","A1(+2)","TinyLFU-LRU","W-TinyLFU-FW"]
pub_theta={"A0":(-0.168,0.157),"A1(-2)":(2.871,0.873),"A1(-1)":(1.537,0.751),"A1(0)":(0.134,0.024),"A1(+1)":(0.292,0.082),"A1(+2)":(0.691,0.114),"TinyLFU-LRU":(0.312,0.112),"W-TinyLFU-FW":(-0.127,0.073)}
thetas={p:rates["CAND"]-rates[p] for p in claim}
for p in claim: print("theta",p,round(thetas[p],3),pub_theta[p][0])
# bootstrap SE resampling configs within family (paired policies via same sample)
rng=random.Random(20261229); fams=sorted(set(r["family"] for r in rows))
boot={p:[] for p in claim}
# precompute config means
cm={}
for f in fams:
 for c in sorted(set(r["config"] for r in rows if r["family"]==f)):
  for p in published: cm[(f,c,p)]=statistics.mean([float(r["adj_rate_c5"]) for r in rows if r["family"]==f and r["config"]==c and r["policy"]==p])
def bal_fast(policy,sample): return statistics.mean([statistics.mean([cm[(f,c,policy)] for c in sample[f]]) for f in fams])
for _ in range(20000):
 sample={f:[rng.choice(sorted(set(r["config"] for r in rows if r["family"]==f))) for _ in range(8)] for f in fams}
 cand=bal_fast("CAND",sample)
 for p in claim: boot[p].append(cand-bal_fast(p,sample))
for p in claim: print("SE",p,round(statistics.pstdev(boot[p]),3),pub_theta[p][1])
