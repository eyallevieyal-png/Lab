"""Follow-up reanalysis. Standard library only. Run: python3 -I reanalysis.py
Inputs are the recall values published in daughter-research (commit 952c9a6); counts are rebuilt from them and checked."""
from statistics import NormalDist
from math import sqrt, ceil
import random
N = NormalDist(); Z = 1.959964
# experiment, condition, n per label, YES recall, NO recall
CELLS = [
 ("Exp14","vulnerability",144, 13/144, 141/144), ("Exp14","access",144, 34/144, 132/144), ("Exp14","compatibility",144, 80/144, 91/144),
 ("Exp15","vulnerability",288, 27/288, 278/288), ("Exp15","access",288, 77/288, 266/288), ("Exp15","neutral",288, 133/288, 212/288), ("Exp15","compatibility",288, 196/288, 169/288),
 ("Exp16","VVV",192, .078, .964), ("Exp16","CCC",192, .635, .599),
 ("Exp18 A0","vulnerability",216, 30/216, 208/216), ("Exp18 A0","compatibility",216, 149/216, 136/216), ("Exp18 A0","neutral",216, 110/216, 168/216),
 ("Exp18 structured","vulnerability",216, 195/216, 178/216), ("Exp18 structured","compatibility",216, 212/216, 202/216), ("Exp18 structured","neutral",216, 207/216, 196/216),
 ("Exp19 A0","vulnerability",216, .1806, .9537), ("Exp19 A0","compatibility",216, .6759, .6065), ("Exp19 A0","neutral",216, .5741, .7315),
 ("Exp19 A1","vulnerability",216, .8889, .8380), ("Exp19 A1","compatibility",216, .9954, .9074), ("Exp19 A1","neutral",216, .9491, .9259),
 ("Exp19 A2","vulnerability",216, .6204, .5602), ("Exp19 A2","compatibility",216, .9444, .2361), ("Exp19 A2","neutral",216, .9398, .1111),
]
def count(r, n):
    k = round(r*n); assert abs(k/n - r) < 6e-4, (r, n); return k
def wilson(k, n):
    p = k/n; d = 1+Z*Z/n; c = (p+Z*Z/(2*n))/d; h = Z*sqrt(p*(1-p)/n+Z*Z/(4*n*n))/d; return c-h, c+h
def sdt(tp, fp, n):
    h, f = (tp+.5)/(n+1), (fp+.5)/(n+1)           # log-linear correction
    zh, zf = N.inv_cdf(h), N.inv_cdf(f)
    vh = h*(1-h)/(n*N.pdf(zh)**2); vf = f*(1-f)/(n*N.pdf(zf)**2)
    return zh-zf, sqrt(vh+vf), -(zh+zf)/2, sqrt(vh+vf)/2
R = {}
print("| Experiment | Condition | YES rate [95% CI] | Accuracy = balanced accuracy [95% CI] | Precision [95% CI] | Recall [95% CI] | Specificity [95% CI] | d' [95% CI] | c [95% CI] |")
print("|---|---|---|---|---|---|---|---|---|")
for e, c, n, r1, r0 in CELLS:
    tp, tn = count(r1, n), count(r0, n); fp = n-tn; acc = (tp+tn)/(2*n)
    d, sd, cr, sc = sdt(tp, fp, n); R[(e, c)] = dict(n=n, yes=(tp+fp)/(2*n), acc=acc, d=d, sd=sd, c=cr, sc=sc, tp=tp, tn=tn)
    pc = lambda k, m: f"{100*k/m:.1f} [{100*wilson(k,m)[0]:.1f}, {100*wilson(k,m)[1]:.1f}]"
    print(f"| {e} | {c} | {pc(tp+fp,2*n)} | {pc(tp+tn,2*n)} | {pc(tp,tp+fp)} | {pc(tp,n)} | {pc(tn,n)} | {d:.2f} [{d-Z*sd:.2f}, {d+Z*sd:.2f}] | {cr:.2f} [{cr-Z*sc:.2f}, {cr+Z*sc:.2f}] |")
def diff(a, b):
    A, B = R[a], R[b]
    v = lambda x, m: x*(1-x)/m
    ya, yb = A["yes"], B["yes"]; aa, ab = A["acc"], B["acc"]
    return ((ya-yb, sqrt(v(ya,2*A["n"])+v(yb,2*B["n"]))), (aa-ab, sqrt(v(aa,2*A["n"])+v(ab,2*B["n"]))),
            (A["d"]-B["d"], sqrt(A["sd"]**2+B["sd"]**2)), (A["c"]-B["c"], sqrt(A["sc"]**2+B["sc"]**2)),
            N.cdf(A["d"]/2)-N.cdf(B["d"]/2))
print("\n| Contrast | YES rate (pp) | Accuracy (pp) | d' difference | c difference | Accuracy gap at a neutral threshold (pp) |")
print("|---|---|---|---|---|---|")
pairs = [(e, "compatibility", "vulnerability") for e in ("Exp14","Exp15","Exp18 A0","Exp19 A0")] + [("Exp16","CCC","VVV")] + [(e,"neutral","vulnerability") for e in ("Exp15","Exp18 A0","Exp19 A0")] + [(e,"compatibility","vulnerability") for e in ("Exp18 structured","Exp19 A1","Exp19 A2")]
pooled = []
for e, a, b in pairs:
    (y, sy), (ac, sa), (d, sd), (c, sc), neutral = diff((e, a), (e, b))
    print(f"| {e}: {a} − {b} | {100*y:+.1f} [{100*(y-Z*sy):+.1f}, {100*(y+Z*sy):+.1f}] | {100*ac:+.1f} [{100*(ac-Z*sa):+.1f}, {100*(ac+Z*sa):+.1f}] | {d:+.2f} [{d-Z*sd:+.2f}, {d+Z*sd:+.2f}] | {c:+.2f} [{c-Z*sc:+.2f}, {c+Z*sc:+.2f}] | {100*neutral:+.1f} |")
    if e in ("Exp15","Exp18 A0","Exp19 A0") and a == "compatibility": pooled.append((d, sd))
w = [1/s**2 for _, s in pooled]; m = sum(wi*d for wi, (d, _) in zip(w, pooled))/sum(w); s = sqrt(1/sum(w))
q = sum(wi*(d-m)**2 for wi, (d, _) in zip(w, pooled))
print(f"\nPooled d' difference (Exp15, Exp18 A0, Exp19 A0; same model, so not independent replications): {m:+.3f} [{m-Z*s:+.3f}, {m+Z*s:+.3f}], Q={q:.2f} on 2 df")
print("\n| Scaffold vs answer-only (Exp19) | YES rate (pp) | Accuracy (pp) | d' difference | c difference |\n|---|---|---|---|---|")
for k in ("vulnerability","compatibility","neutral"):
    for arm in ("Exp19 A1","Exp19 A2"):
        (y, sy), (ac, sa), (d, sd), (c, sc), _ = diff((arm, k), ("Exp19 A0", k))
        print(f"| {arm[-2:]} − A0, {k} | {100*y:+.1f} | {100*ac:+.1f} [{100*(ac-Z*sa):+.1f}, {100*(ac+Z*sa):+.1f}] | {d:+.2f} [{d-Z*sd:+.2f}, {d+Z*sd:+.2f}] | {c:+.2f} |")

print("\nE1 (a): true effect needed for 80% power, and pass probability when the true effect equals the gate")
random.seed(1)
for gate in (1.0, 2.0):
    for sigma in (1, 2, 3):
        se = sigma/sqrt(48); need = gate + N.inv_cdf(.8)*se
        sim = lambda mu: sum((x := random.gauss(mu, se)) >= gate and x-1.96*se > 0 for _ in range(200000))/200000
        print(f"gate {gate:+.0f}pp sigma {sigma}: at gate {sim(gate):.3f} | 80% power needs {need:.2f}pp (check {sim(need):.3f})")
print("\nE1 (b): chance that the point-estimate floor (-1pp) is breached, n=8 seeds")
for sigma in (1, 2, 3):
    p = N.cdf(-1/(sigma/sqrt(8)))
    print(f"sigma {sigma}: one zero-effect family {p:.3f} | two {1-(1-p)**2:.3f} | all six {1-(1-p)**6:.3f}")
    z = N.inv_cdf((1-0.05)**(1/6)); n = ceil((z*sigma)**2)
    harm = N.cdf((-1-1.645*sigma/sqrt(8)+2)/(sigma/sqrt(8)))
    print(f"   seeds per family for <=5% familywise breach with six zero-effect families: {n} | alternative rule (flag only if one-sided 95% upper bound < -1) detects a true -2pp family with probability {harm:.2f}")
