#!/usr/bin/env python3
"""Experiment 12 (Exp5c): negative skewness and cap, rule (b) only.
New synthetic design analysis, not E1 evidence; Exp9 unchanged.
Protocol: EXP5C_NEGSKEW_CAP_PROTOCOL.md (committed before the run).
0 GPU, $0, CPU only. --smoke: deterministic checks, no random draws.
"""
import argparse, json, math, os, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy import stats

MASTER_SEED = 20270102
REPS = 200_000
FAMILIES = 6
CHUNK_REPS = 5_000
M_VALUES = [24, 52]
SD_VALUES = [2.0, 3.0, 4.0, 4.5, 5.0]
CAP_VALUES = [None, 128]
SKEWS = [-1.0, -0.5, -0.25, 0.0, 0.25, 0.5]
SCENARIOS = [("zero", 0.0), ("harm-1.5", -1.5), ("harm-2", -2.0)]
ALPHA = 0.004
FLOOR_PP = 1.0
# Exp9 shared cells (rule b): key skew|m|sd|cap|scenario ->
# [joint rate, joint MC SE, family0 rate, family0 MC SE]
EXP9_REF = json.loads("""{"0.0|24|2.0|None|harm-1.5": [0.92545, 0.0005873342212914211, 0.92438, 0.0005911920821526622], "0.0|24|2.0|None|harm-2": [0.99716, 0.0001189944200372428, 0.99712, 0.00011982707540451769], "0.0|24|2.0|None|zero": [0.0172, 0.0002907246119612167, 0.00291, 0.00012044774593158646], "0.0|24|2.0|128|harm-1.5": [0.92545, 0.0005873342212914211, 0.92438, 0.0005911920821526622], "0.0|24|2.0|128|harm-2": [0.99716, 0.0001189944200372428, 0.99712, 0.00011982707540451769], "0.0|24|2.0|128|zero": [0.0172, 0.0002907246119612167, 0.00291, 0.00012044774593158646], "0.0|24|3.0|None|harm-1.5": [0.921995, 0.0005996674910940228, 0.92032, 0.0006055208402689373], "0.0|24|3.0|None|harm-2": [0.996085, 0.00013963654204756005, 0.995985, 0.0001414015518832801], "0.0|24|3.0|None|zero": [0.022955, 0.00033487361776497114, 0.003795, 0.00013748814448889766], "0.0|24|3.0|128|harm-1.5": [0.921855, 0.0006001598077803945, 0.92018, 0.0006060064669621935], "0.0|24|3.0|128|harm-2": [0.996085, 0.00013963654204756005, 0.995985, 0.0001414015518832801], "0.0|24|3.0|128|zero": [0.02296, 0.0003349092294936047, 0.003795, 0.00013748814448889766], "0.0|24|4.0|None|harm-1.5": [0.92213, 0.0005991922191584267, 0.92044, 0.0006051041497130886], "0.0|24|4.0|None|harm-2": [0.996305, 0.00013567142246987763, 0.99621, 0.00013739788753834538], "0.0|24|4.0|None|zero": [0.02293, 0.00033469549668317916, 0.003795, 0.00013748814448889766], "0.0|24|4.0|128|harm-1.5": [0.911315, 0.0006356884880780838, 0.909045, 0.0006429704035762455], "0.0|24|4.0|128|harm-2": [0.995585, 0.00014824823396924407, 0.995475, 0.00015007538730584706], "0.0|24|4.0|128|zero": [0.02718, 0.00036360175742149544, 0.004475, 0.00014924768633047547], "0.0|52|2.0|None|harm-1.5": [0.963665, 0.0004184182582954525, 0.96363, 0.000418612130139584], "0.0|52|2.0|None|harm-2": [0.999775, 3.353724608551146e-05, 0.999775, 3.353724608551146e-05], "0.0|52|2.0|None|zero": [0.000895, 6.686549839042555e-05, 0.000145, 2.6923871842660372e-05], "0.0|52|2.0|128|harm-1.5": [0.963665, 0.0004184182582954525, 0.96363, 0.000418612130139584], "0.0|52|2.0|128|harm-2": [0.999775, 3.353724608551146e-05, 0.999775, 3.353724608551146e-05], "0.0|52|2.0|128|zero": [0.000895, 6.686549839042555e-05, 0.000145, 2.6923871842660372e-05], "0.0|52|3.0|None|harm-1.5": [0.915805, 0.0006209114348077349, 0.914315, 0.0006258717151901019], "0.0|52|3.0|None|harm-2": [0.996405, 0.00013382966739478985, 0.99631, 0.00013557993767515848], "0.0|52|3.0|None|zero": [0.02143, 0.0003238113270100353, 0.00365, 0.00013484579155464955], "0.0|52|3.0|128|harm-1.5": [0.915805, 0.0006209114348077349, 0.914315, 0.0006258717151901019], "0.0|52|3.0|128|harm-2": [0.996405, 0.00013382966739478985, 0.99631, 0.00013557993767515848], "0.0|52|3.0|128|zero": [0.02143, 0.0003238113270100353, 0.00365, 0.00013484579155464955], "0.0|52|4.0|None|harm-1.5": [0.914905, 0.0006239144211147873, 0.913235, 0.00062943162764116], "0.0|52|4.0|None|harm-2": [0.99615, 0.00013847702878095017, 0.99601, 0.00014096240456235216], "0.0|52|4.0|None|zero": [0.02297, 0.00033498044047376854, 0.00382, 0.00013793852978772827], "0.0|52|4.0|128|harm-1.5": [0.9099, 0.0006402421026455538, 0.908035, 0.0006461711800096007], "0.0|52|4.0|128|harm-2": [0.9959, 0.00014288439382941707, 0.99574, 0.00014563400015106434], "0.0|52|4.0|128|zero": [0.025145, 0.00035009090944353296, 0.004235, 0.000145207864370357], "0.25|24|2.0|None|harm-1.5": [0.932135, 0.0005624026216821894, 0.93089, 0.0005671587427696059], "0.25|24|2.0|None|harm-2": [0.997675, 0.0001076938803971707, 0.997625, 0.00010884299185064732], "0.25|24|2.0|None|zero": [0.02084, 0.00031941895998828876, 0.003385, 0.00012987574398246965], "0.25|24|2.0|128|harm-1.5": [0.932135, 0.0005624026216821894, 0.93089, 0.0005671587427696059], "0.25|24|2.0|128|harm-2": [0.997675, 0.0001076938803971707, 0.997625, 0.00010884299185064732], "0.25|24|2.0|128|zero": [0.02084, 0.00031941895998828876, 0.003385, 0.00012987574398246965], "0.25|24|3.0|None|harm-1.5": [0.92699, 0.0005817196055661182, 0.925175, 0.0005883290719274377], "0.25|24|3.0|None|harm-2": [0.996865, 0.00012500343545279063, 0.996755, 0.0001271705542765316], "0.25|24|3.0|None|zero": [0.030055, 0.0003817832956992749, 0.004975, 0.00015732529000449992], "0.25|24|3.0|128|harm-1.5": [0.92681, 0.0005823797038874207, 0.924985, 0.0005890150667640007], "0.25|24|3.0|128|harm-2": [0.996865, 0.00012500343545279063, 0.996755, 0.0001271705542765316], "0.25|24|3.0|128|zero": [0.030055, 0.0003817832956992749, 0.004975, 0.00015732529000449992], "0.25|24|4.0|None|harm-1.5": [0.925425, 0.0005874247584797561, 0.923625, 0.0005938933379614558], "0.25|24|4.0|None|harm-2": [0.996545, 0.00013120714490834684, 0.99647, 0.00013261860917684277], "0.25|24|4.0|None|zero": [0.028735, 0.00037355923074527286, 0.0048, 0.00015454708020535359], "0.25|24|4.0|128|harm-1.5": [0.91184, 0.0006339866497017111, 0.90927, 0.000642254105086141], "0.25|24|4.0|128|harm-2": [0.99552, 0.00014933066664285735, 0.995405, 0.0001512264192361906], "0.25|24|4.0|128|zero": [0.03181, 0.00039241638536126393, 0.005335, 0.00016288857809865], "0.25|52|2.0|None|harm-1.5": [0.9636, 0.0004187782229295119, 0.96358, 0.00041888890890067745], "0.25|52|2.0|None|harm-2": [0.99987, 2.5493440332756532e-05, 0.99987, 2.5493440332756532e-05], "0.25|52|2.0|None|zero": [0.00072, 5.997839611059969e-05, 0.000135, 2.5979008352899074e-05], "0.25|52|2.0|128|harm-1.5": [0.9636, 0.0004187782229295119, 0.96358, 0.00041888890890067745], "0.25|52|2.0|128|harm-2": [0.99987, 2.5493440332756532e-05, 0.99987, 2.5493440332756532e-05], "0.25|52|2.0|128|zero": [0.00072, 5.997839611059969e-05, 0.000135, 2.5979008352899074e-05], "0.25|52|3.0|None|harm-1.5": [0.92286, 0.0005966130253355185, 0.92111, 0.0006027701381953157], "0.25|52|3.0|None|harm-2": [0.99728, 0.00011646032800915394, 0.997245, 0.00011720516146910835], "0.25|52|3.0|None|zero": [0.0254, 0.0003518155766875594, 0.00436, 0.00014732600585096986], "0.25|52|3.0|128|harm-1.5": [0.92285, 0.0005966484622455674, 0.9211, 0.0006028050679946212], "0.25|52|3.0|128|harm-2": [0.99728, 0.00011646032800915394, 0.997245, 0.00011720516146910835], "0.25|52|3.0|128|zero": [0.0254, 0.0003518155766875594, 0.00436, 0.00014732600585096986], "0.25|52|4.0|None|harm-1.5": [0.92033, 0.0006054861315505088, 0.918385, 0.0006121845790895095], "0.25|52|4.0|None|harm-2": [0.996665, 0.00012891620873652733, 0.9966, 0.00013016220649635514], "0.25|52|4.0|None|zero": [0.028135, 0.00036975276723102426, 0.00474, 0.00015358275293795198], "0.25|52|4.0|128|harm-1.5": [0.91365, 0.0006280671839063081, 0.91151, 0.0006350571623877648], "0.25|52|4.0|128|harm-2": [0.996135, 0.00013874548235888633, 0.99607, 0.0001399027358560223], "0.25|52|4.0|128|zero": [0.02922, 0.0003766045113909285, 0.00499, 0.0001575610976732518], "0.5|24|2.0|None|harm-1.5": [0.939, 0.0005351588549206677, 0.93789, 0.000539686704950196], "0.5|24|2.0|None|harm-2": [0.998305, 9.198170945900066e-05, 0.998285, 9.252185620165708e-05], "0.5|24|2.0|None|zero": [0.022615, 0.0003324421887712208, 0.00369, 0.00013557993767515902], "0.5|24|2.0|128|harm-1.5": [0.939, 0.0005351588549206677, 0.93789, 0.000539686704950196], "0.5|24|2.0|128|harm-2": [0.998305, 9.198170945900066e-05, 0.998285, 9.252185620165708e-05], "0.5|24|2.0|128|zero": [0.022615, 0.0003324421887712208, 0.00369, 0.00013557993767515902], "0.5|24|3.0|None|harm-1.5": [0.933875, 0.0005556639468914642, 0.93181, 0.0005636493763857101], "0.5|24|3.0|None|harm-2": [0.99766, 0.00010803990929281662, 0.997565, 0.0001102059611590944], "0.5|24|3.0|None|zero": [0.03856, 0.00043054109211549134, 0.00658, 0.00018078583462207432], "0.5|24|3.0|128|harm-1.5": [0.93346, 0.0005572810260541805, 0.93138, 0.0005652932672516099], "0.5|24|3.0|128|harm-2": [0.997645, 0.00010838482308423067, 0.99755, 0.00011054405230495109], "0.5|24|3.0|128|zero": [0.03856, 0.00043054109211549134, 0.00658, 0.00018078583462207432], "0.5|24|4.0|None|harm-1.5": [0.929515, 0.0005723498264828951, 0.9273, 0.0005805803561954193], "0.5|24|4.0|None|harm-2": [0.99711, 0.0001200343263404254, 0.99698, 0.00012269636506433317], "0.5|24|4.0|None|zero": [0.03602, 0.0004166686909284162, 0.006, 0.00017268468374467957], "0.5|24|4.0|128|harm-1.5": [0.913695, 0.0006279189715839137, 0.910695, 0.0006376896462033863], "0.5|24|4.0|128|harm-2": [0.99592, 0.00014253690048545277, 0.99575, 0.0001454636982205522], "0.5|24|4.0|128|zero": [0.038125, 0.00042820254772128573, 0.006315, 0.00017713160044159257], "0.5|52|2.0|None|harm-1.5": [0.962495, 0.000424843353337439, 0.96249, 0.0004248705679380489], "0.5|52|2.0|None|harm-2": [0.99976, 3.463685897999543e-05, 0.99976, 3.463685897999543e-05], "0.5|52|2.0|None|zero": [0.00048, 4.897803589365339e-05, 0.000115, 2.397777877535782e-05], "0.5|52|2.0|128|harm-1.5": [0.962495, 0.000424843353337439, 0.96249, 0.0004248705679380489], "0.5|52|2.0|128|harm-2": [0.99976, 3.463685897999543e-05, 0.99976, 3.463685897999543e-05], "0.5|52|2.0|128|zero": [0.00048, 4.897803589365339e-05, 0.000115, 2.397777877535782e-05], "0.5|52|3.0|None|harm-1.5": [0.92739, 0.0005802490323128508, 0.92567, 0.000586536661684502], "0.5|52|3.0|None|harm-2": [0.997685, 0.00010746256964636469, 0.99765, 0.00010826997506234043], "0.5|52|3.0|None|zero": [0.028375, 0.0003712806174243412, 0.004975, 0.00015732529000449992], "0.5|52|3.0|128|harm-1.5": [0.927375, 0.0005803042709432701, 0.925655, 0.0005865910883017232], "0.5|52|3.0|128|harm-2": [0.997685, 0.00010746256964636469, 0.99765, 0.00010826997506234043], "0.5|52|3.0|128|zero": [0.028375, 0.0003712806174243412, 0.004975, 0.00015732529000449992], "0.5|52|4.0|None|harm-1.5": [0.923895, 0.0005929292916318099, 0.921705, 0.0006006866611428958], "0.5|52|4.0|None|harm-2": [0.9973, 0.00011603253853984312, 0.99724, 0.00011731117593818554], "0.5|52|4.0|None|zero": [0.0351, 0.00041150935590822233, 0.00592, 0.00017153649174446816], "0.5|52|4.0|128|harm-1.5": [0.91556, 0.0006217309964928561, 0.912995, 0.0006302187317709622], "0.5|52|4.0|128|harm-2": [0.99634, 0.0001350297078423855, 0.996255, 0.00013658284985678103], "0.5|52|4.0|128|zero": [0.03565, 0.00041460268631546515, 0.006025, 0.00017304189341023753]}""")

def stein_mult(m):
    t = stats.t.ppf(1.0 - ALPHA, m - 1)
    return float(t * t)

def lognormal_params(g):
    disc = math.sqrt((g / 2.0) ** 2 + 1.0)
    u = (g / 2.0 + disc) ** (1.0 / 3.0) - (disc - g / 2.0) ** (1.0 / 3.0)
    return u, math.sqrt(math.log(1.0 + u * u))

def draw(rng, skew, size):
    z = rng.standard_normal(size)
    if skew == 0.0:
        return z
    u, a = lognormal_params(abs(skew))
    y = (np.exp(a * z - 0.5 * a * a) - 1.0) / u
    return -y if skew < 0 else y

def run_task(task):
    skew_idx, m = task
    skew = SKEWS[skew_idx]
    mult = stein_mult(m)
    rng = np.random.default_rng(np.random.SeedSequence([MASTER_SEED, skew_idx, m]))
    acc = {(sd, cap, scen): [0, 0, 0, 0, 0.0] for sd in SD_VALUES
           for cap in CAP_VALUES for scen, _ in SCENARIOS}
    max_sd = max(SD_VALUES)
    done = 0
    while done < REPS:
        r = min(CHUNK_REPS, REPS - done)
        f = r * FAMILIES
        first = draw(rng, skew, (f, m))
        sum1_first = first.sum(axis=1)
        s_std = first.std(axis=1, ddof=1)
        del first
        n_max = np.maximum(m, np.ceil(mult * (max_sd * s_std) ** 2)).astype(np.int64)
        k_max = n_max - m
        total_top = int(k_max.sum())
        if total_top > 0:
            top = draw(rng, skew, total_top)
            cum = np.empty(total_top + 1, dtype=np.float64); cum[0] = 0.0
            np.cumsum(top, out=cum[1:]); del top
        else:
            cum = np.zeros(1, dtype=np.float64)
        starts = np.zeros(f, dtype=np.int64)
        if f > 1:
            np.cumsum(k_max[:-1], out=starts[1:])
        for sd in SD_VALUES:
            n_req = np.maximum(m, np.ceil(mult * (sd * s_std) ** 2)).astype(np.int64)
            for cap in CAP_VALUES:
                n_act = n_req if cap is None else np.minimum(n_req, cap)
                kk = n_act - m
                s1 = sum1_first + (cum[starts + kk] - cum[starts])
                mean_pp = (sd * s1 / n_act).reshape(r, FAMILIES)
                total_seeds = n_act.reshape(r, FAMILIES).sum(axis=1)
                over_any = ((n_req > cap).reshape(r, FAMILIES).any(axis=1)
                            if cap is not None else None)
                for scen, delta in SCENARIOS:
                    xbar = mean_pp.copy(); xbar[:, 0] += delta
                    flag = xbar < -FLOOR_PP
                    a = acc[(sd, cap, scen)]
                    a[0] += int(flag.any(axis=1).sum())
                    a[1] += int(flag[:, 0].sum())
                    if over_any is not None:
                        a[2] += int(over_any.sum())
                    a[3] += int(total_seeds.sum())
                    a[4] += float((total_seeds.astype(np.float64) ** 2).sum())
        done += r
    cells = []
    for (sd, cap, scen), (jc, f0c, oc, ts, ts2) in acc.items():
        pj, pf = jc / REPS, f0c / REPS
        mean_total = ts / REPS
        var_total = max(ts2 / REPS - mean_total ** 2, 0.0)
        cells.append({"skewness": skew, "m": m, "sd_pp": sd, "cap": cap,
            "scenario": scen, "reps": REPS,
            "joint_flag_count": jc, "joint_flag_rate": pj,
            "joint_mc_se": math.sqrt(pj * (1 - pj) / REPS),
            "family0_flag_count": f0c, "family0_flag_rate": pf,
            "family0_mc_se": math.sqrt(pf * (1 - pf) / REPS),
            "p_any_over_cap": (oc / REPS) if cap is not None else None,
            "p_any_over_cap_mc_se": (math.sqrt((oc / REPS) * (1 - oc / REPS) / REPS)
                                     if cap is not None else None),
            "mean_total_seeds": mean_total,
            "mean_total_seeds_mc_se": math.sqrt(var_total / REPS)})
    return cells

def decision(cells):
    def get(skew=None, cap="any", scen=None, sd=None):
        return [c for c in cells if (skew is None or c["skewness"] in skew)
                and (cap == "any" or c["cap"] == cap)
                and (scen is None or c["scenario"] == scen)
                and (sd is None or c["sd_pp"] in sd)]
    u_cells = get(skew=[-0.5, -0.25], cap=None, scen="harm-1.5", sd=[2.0, 3.0, 4.0])
    u_min = min(c["family0_flag_rate"] for c in u_cells)
    u_min_m05 = min(c["family0_flag_rate"] for c in u_cells if c["skewness"] == -0.5)
    miss = {}
    for g in (-0.5, -1.0):
        cs = get(skew=[g], cap=None, scen="harm-2", sd=[2.0, 3.0, 4.0])
        miss[str(g)] = max(1.0 - c["family0_flag_rate"] for c in cs)
    c_pass, c_detail = {}, {}
    for sd in SD_VALUES:
        zero = get(skew=[-0.5, -0.25, 0.0, 0.25, 0.5], cap=128, scen="zero", sd=[sd])
        det = get(skew=[-0.5, -0.25, 0.0, 0.25, 0.5], cap=128, scen="harm-1.5", sd=[sd])
        ok = (all(c["joint_flag_rate"] <= 0.052 for c in zero)
              and all(c["family0_flag_rate"] >= 0.80 for c in det))
        c_pass[str(sd)] = bool(ok)
        c_detail[str(sd)] = {
            "max_joint_false": max(c["joint_flag_rate"] for c in zero),
            "min_detection": min(c["family0_flag_rate"] for c in det)}
    limit = None
    for sd in SD_VALUES:
        if c_pass[str(sd)]:
            limit = sd
        else:
            break
    # Exp9 shared-cell consistency, 4 combined MC SE
    worst, n_checked, breaches = 0.0, 0, []
    for c in cells:
        key = f"{c['skewness']}|{c['m']}|{c['sd_pp']}|{c['cap']}|{c['scenario']}"
        if key not in EXP9_REF:
            continue
        rj, sej, rf, sef = EXP9_REF[key]
        for rate, se, ref, ref_se, name in (
                (c["joint_flag_rate"], c["joint_mc_se"], rj, sej, "joint"),
                (c["family0_flag_rate"], c["family0_mc_se"], rf, sef, "family0")):
            z = abs(rate - ref) / math.sqrt(se ** 2 + ref_se ** 2)
            worst = max(worst, z); n_checked += 1
            if z > 4.0:
                breaches.append({"key": key, "metric": name, "z": z,
                                 "rate": rate, "exp9_rate": ref})
    return {"U_pass": bool(u_min >= 0.80), "U_min_detection": u_min,
            "U_min_detection_skew-0.5": u_min_m05,
            "worst_uncapped_harm2_miss": miss,
            "C_pass_by_sd": c_pass, "C_detail_by_sd": c_detail,
            "C_sd_limit": limit,
            "exp9_shared_check": {"comparisons": n_checked,
                "worst_z": worst, "breaches_over_4se": breaches,
                "pass": not breaches}}

def smoke():
    for g in (0.25, 0.5, 1.0):
        u, a = lognormal_params(g)
        assert abs(u ** 3 + 3 * u - g) < 1e-12
    assert stein_mult(24) > stein_mult(52) > 1.0
    assert len(EXP9_REF) == 108
    print("SMOKE PASS: deterministic checks only; no random draws")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--out", default="exp5c_results.json")
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    args = ap.parse_args()
    if args.smoke:
        return smoke()
    tasks = [(i, m) for i in range(len(SKEWS)) for m in M_VALUES]
    t0 = time.time(); cells = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for task_cells in ex.map(run_task, tasks):
            cells.extend(task_cells)
            print(f"task done skew={task_cells[0]['skewness']} m={task_cells[0]['m']} "
                  f"elapsed={time.time()-t0:.1f}s", flush=True)
    cells.sort(key=lambda c: (c["skewness"], c["m"], c["sd_pp"],
                              -1 if c["cap"] is None else c["cap"], c["scenario"]))
    assert len(cells) == 360, len(cells)
    out = {"experiment": "12 (Exp5c)",
           "label": "new synthetic design analysis, not E1 evidence; Exp9 unchanged; "
                    "C informed by seen Exp9 capped cells, not blind",
           "protocol": "EXP5C_NEGSKEW_CAP_PROTOCOL.md",
           "master_seed": MASTER_SEED, "reps_per_cell": REPS,
           "families": FAMILIES, "numpy_version": np.__version__,
           "runtime_seconds": time.time() - t0,
           "decision": decision(cells), "cells": cells}
    with open(args.out, "w") as fh:
        json.dump(out, fh, indent=1)
    print(f"wrote {args.out}: {len(cells)} cells, {out['runtime_seconds']:.1f}s")
    print(json.dumps(out["decision"], indent=1))
    return 0

if __name__ == "__main__":
    sys.exit(main())
