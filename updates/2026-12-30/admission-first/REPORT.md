# Admission-First Memory Management — דוח הרצה 2026-12-28

## Verdict: **FAIL**

המועמד A2 (drift-triggered relaxation) לא עבר את שער GP ולא את G3/G4/G5/G6. זה FAIL קונקלוסיבי לפי הכללים הקפואים, לא INCONCLUSIVE: גבולות סימולטניים עליונים מתחת ל-+1.0pp עבור שישה מחברי S_claim. שום סף לא הוזז.

Claim scope: S_claim = {A0, A1(-2), A1(-1), A1(0), A1(+1), A1(+2), TinyLFU-LRU, W-TinyLFU-FW}. A0 בפנים (D1), W-TinyLFU-AW בחוץ כי לא מומש/נבדק לפני freeze (D2) — אין טענת full W-TinyLFU. גבולות תחתונים הם מול 0, לא מול +1.0pp.

## עיצוב שהורץ

- Validation: 8 משפחות × 4 configs × 12 seeds = 384 traces, cap=128, N=30,000. גריד A2 של 32 קומבינציות + A3×2; נבחר A2 (base margin 0, relaxed -2, theta_drop 0.05, theta_new 0.35, theta_exit 0.025, T_relax 1000, T_cool 2000) עם balanced hit rate 64.96% מול A3 64.52% (כלל בחירה קפוא, תיקו ל-A2).
- Power (Section 8.1): planning simulation על covariance מ-validation, mu_design=1.25pp. Predicted joint GP power governing: nf=4: 0.123, nf=8: 0.363. התקרה 64 configs נקשרה (cap_bound=true); לא נטען 80%.
- Held-out (פעם אחת): 8 משפחות × 8 configs × 12 seeds = 768 traces + held-out family 48 traces (HF1/HF2, 2 configs × 12 seeds כל אחת) + scale check cap=512/N=100,000 (8 configs × 3 seeds).
- Inference: estimand מאוזן w_f=1/8, stratified cluster bootstrap בתוך משפחות, 20,000 resamples, simultaneous max-t q=2.472 (seed 20261229). c_trigger=5 ראשי.
- Freeze hashes: code_sha256=12794cce16a71b290ea5a460d93e8bcd5d5599969cb1ec2e0187e81b96401748, config_sha256=a480b056bda35a73dcc04a094ce2f4cec298e023db027aa63494cdd4b592ea47 (לפני יצירת held-out; סקריפט הניתוח הושלם אחרי freeze ה-validation אך לפני יצירת held-out — סטייה מתועדת למטה).

## תוצאות ראשיות (held-out, c_trigger=5)

| מדיניות | balanced adj. hit rate % |
|---|---:|
| A4 | 64.18 |
| A5 | 63.94 |
| A0 | 63.89 |
| W-TinyLFU-FW | 63.84 |
| SECONDARY | 63.74 |
| CAND | 63.72 |
| A1(0) | 63.58 |
| A1(+1) | 63.42 |
| TinyLFU-LRU | 63.41 |
| A1(+2) | 63.03 |
| A1(-1) | 62.18 |
| A1(-2) | 60.85 |
| LRU | 57.22 |

| p in S_claim | theta_hat (pp) | SE | L (simult.) | U (simult.) |
|---|---:|---:|---:|---:|
| A0 | -0.168 | 0.157 | -0.557 | 0.220 |
| A1(-2) | 2.871 | 0.873 | 0.712 | 5.030 |
| A1(-1) | 1.537 | 0.751 | -0.321 | 3.394 |
| A1(0) | 0.134 | 0.024 | 0.075 | 0.192 |
| A1(+1) | 0.292 | 0.082 | 0.089 | 0.496 |
| A1(+2) | 0.691 | 0.114 | 0.409 | 0.972 |
| TinyLFU-LRU | 0.312 | 0.112 | 0.036 | 0.588 |
| W-TinyLFU-FW | -0.127 | 0.073 | -0.306 | 0.053 |

min_p theta_hat = **-0.168pp** (binding: A0); min_p L = -0.557pp (binding: A0). GP FAIL כי U_p < +1.0pp עבור: A0, A1(0), A1(+1), A1(+2), TinyLFU-LRU, W-TinyLFU-FW.

## שערים

- **GP: FAIL** (למעלה).
- **G3 (F1+F3)/2: FAIL** — min_p = -1.825pp < +2.0 (binding A0). מרווחים: A0 -1.825, A1(-2) -1.285, A1(-1) -0.479, A1(0) 0.362, A1(+1) 1.580, A1(+2) 2.822, TinyLFU-LRU -1.000, W-TinyLFU-FW 0.334.
- **G4 safety: FAIL** — min_p פר-משפחה: F1 -2.161 (A1(-2), floor -1.0), F2 -0.107 (A1(+2), floor -1.0), F3 -1.550 (A0, floor -1.0), F4 -0.539 (W-TinyLFU-FW, floor -0.5), F5 -1.856 (A1(+2), floor -0.5), F6 -0.296 (A1(+2), floor -0.5), F7 -0.880 (W-TinyLFU-FW, floor -1.0), F8 -0.908 (A1(-2), floor -1.0).
- **G5 held-out family: FAIL** — min_p = -0.589pp < 0. מרווחים: A0 -0.589, A1(-2) -0.291, A1(-1) -0.211, A1(0) 0.000, A1(+1) 0.543, A1(+2) 1.097, TinyLFU-LRU -0.288, W-TinyLFU-FW -0.227.
- **G6 overhead: FAIL על CPU** — candidate 224.5 ns/req מול A1(0) 123.4 (ratio 1.82x > 1.2x; median של 5 חזרות, 16 traces, C++). Metadata מוצהר 1715B <= 1776B — עובר. Median false triggers ב-F6/F4/F5: 0.0 ל-10k — עובר.
- c_trigger sensitivity min_p: c=0: -0.146pp; c=5: -0.168pp; c=25: -0.260pp. גם ב-c=0 אין PASS — עלות trigger אינה ההסבר.

## פר-משפחה (theta_hat pp, candidate מול כל p)

| משפחה | A0 | A1(-2) | A1(-1) | A1(0) | A1(+1) | A1(+2) | TinyLFU-LRU | W-TinyLFU-FW | min_p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F1 | -2.10 | -2.16 | -0.95 | 0.00 | 0.89 | 1.75 | -1.38 | -0.48 | -2.16 |
| F2 | 0.51 | 1.55 | 0.58 | 0.00 | -0.11 | -0.11 | 0.93 | -0.09 | -0.11 |
| F3 | -1.55 | -0.41 | -0.01 | 0.72 | 2.27 | 3.89 | -0.63 | 1.15 | -1.55 |
| F4 | 0.72 | 2.55 | 1.28 | -0.00 | -0.43 | -0.42 | 1.50 | -0.54 | -0.54 |
| F5 | 2.12 | 21.02 | 10.91 | 0.00 | -1.52 | -1.86 | 1.63 | 0.37 | -1.86 |
| F6 | 0.27 | 2.07 | 0.82 | 0.00 | -0.25 | -0.30 | 0.71 | -0.24 | -0.30 |
| F7 | -0.58 | -0.75 | 0.11 | 0.35 | 0.99 | 1.98 | -0.26 | -0.88 | -0.88 |
| F8 | -0.73 | -0.91 | -0.45 | 0.00 | 0.50 | 0.58 | -0.02 | -0.30 | -0.91 |

Triggers פר-trace / זמן ב-relaxed: F1 0.98/0.7%, F2 0.00/0.0%, F3 3.97/11.0%, F4 0.05/0.0%, F5 0.00/0.0%, F6 0.00/0.0%, F7 5.99/9.7%, F8 0.00/0.0%.

## דיאגנוסטיקה (לא שערים, לא מציל verdict)

- A5 Oracle-Timed subgroup (F1+F3) min_p = -0.260pp < +1pp: גם relaxation בתזמון מושלם, באותה עוצמה/משך, לא מנצח את כל S_claim בתת-הקבוצה. לפי Section 12, H1 נכשל עבור פעולת relaxation זו.
- A4 (adaptive sketch aging, אותו detector) balanced margins: min_p = 0.291pp (מול A0 0.291), כל המרווחים חיוביים אך רחוק מ-+1pp מול רוב החברים. רמז שהמנגנון הפעיל הוא שכחה מהירה ולא admission relaxation — היפותזה לתיקון, לא אישור. A4 לא היה מועמד ולא נבחר.
- Secondary A3 margins min_p = -0.146pp (binding A0) — גם הוא לא עובר.
- Scale cap=512 min_p = -1.525pp (binding W-TinyLFU-FW -1.525; מול A0 -1.162). משני בלבד, לא מציל.
- A0 distinct keys ממוצע 4187 (metadata לא חסום — האסימטריה מתועדת; A0 בפנים לפי D1 ואסור לפסול אותו בדיעבד).
- Validation margins של המועמד כבר היו שליליים מול A0 (-0.115) ו-FW (-0.086); held-out אישר. Admission עצמו שווה הרבה (LRU 57.22% מול ~63.9% למדיניות admission), אבל adaptivity מעל static admission לא הוכחה.

## Falsification checklist (Section 12)

1. A5 min_p subgroup < +1pp (-0.260): **כן** — relaxation action זו לא עוזרת גם בתזמון מושלם; H1 נכשל עבורו.
2. Detector capture / false triggers: triggers נדירים (F1 0.98/trace, relaxed 0.7% מהזמן ב-F1); הבעיה אינה false triggers (0 ביציב) אלא שהפעולה עצמה חלשה/מאוחרת מול static -2 ב-fast drift.
3. Static margin בתוך 1pp: **כן** — A1(0) ב-0.134pp בלבד; H4 נכשל. המלצה: static margin tuning.
4. מול TinyLFU-LRU/FW: מול FW שלילי (-0.127), מול TinyLFU-LRU 0.312pp בלבד; H5 נכשל.
5. מול A0: שלילי (-0.168pp); exact-count admission לא הובס, ואסור לפסול בדיעבד.
6. c_trigger/CPU: FAIL גם ב-c=0; CPU ratio 1.82x נכשל G6.
7. Held-out family שלילי: **כן** (min_p -0.589pp); אין הכללה.
8. Family-specialist: A1(-2) מנצח ב-F1 ב-2.16pp, A1(+2) ב-F5 ב-1.86pp; H3 נכשל באותם regimes.
9. Transition penalty: לא נמדד בנפרד; hit rate לא עלה מול החזקים, אז אין טענת מנגנון.
10. A4 מול A2: A4 טוב יותר (min_p 0.291 מול -0.168); המרכיב הפעיל כנראה sketch aging.

## בדיקות יחידה

Cyclic ws=1.25cap: LRU 0.0%, A1(0) 79.63%, TinyLFU-LRU 71.41%, W-TinyLFU-FW 77.84%; A1(-2/-1) קורסים ל-0% (relaxation מלא = thrash). Stationary TinyLFU-LRU 73.85% >= LRU 66.3%. Scan A1(0) 44.79% > LRU 35.88%. דטרמיניזם FW תחת seed קבוע: PASS. Metadata bound 1,776B מאומת חשבונית.

## סטיות ומגבלות (מפורשות)

1. A0 replica bit-for-bit מול traces קודמים: לא בוצע — ה-traces הקודמים אינם ב-workspace. A0 מומש מ-Section 2.
2. Ablation factorial מלא (eviction × sketch) לא הורץ; A4/A5/secondary/scale דווחו. Exploratory בלבד.
3. Sensitivity intervals הם קירובים מתויגים (CR2-approx t עם df=configs-8, Wilcoxon על config means); לא שינו verdict (FAIL קונקלוסיבי מהגבולות הראשיים).
4. סקריפט held-out/ניתוח הושלם אחרי freeze ה-validation אך לפני יצירת held-out traces; שערים/ספים לא שונו.
5. CPU נמדד במימוש C++ (לא Python); היחס מול A1(0) הוא המדד, אך מימוש אחר יכול לשנותו. Ghost scan של 32 רשומות לכל גישה הוא חשוד עיקרי.
6. Workloads סינתטיים בלבד; אין טענת LLM-serving. S_claim בלי AW; cap=128 ראשי; strata של 8 configs — bootstrap מקורב.
7. Predicted power בתקרה הייתה 0.363 בלבד ב-mu_design=1.25pp; אבל התוצאה אינה INCONCLUSIVE גבולי — המרווחים הנקודתיים עצמם שליליים/קטנים.

## מסקנה לכיוון הבא

Admission-First כפי שנוסח (relaxation של margin אחרי drift) **נכשל** מול S_claim המלא. הממצאים שמצדיקים פרוטוקול חדש, לא שינוי ספים: (א) A4 sketch-aging היה הטוב מבין הווריאנטים האדפטיביים אך עדיין <<+1pp; (ב) static margin שלילי חזק ב-fast drift והרסני ב-cyclic — בעיית בחירת margin פר-regime, לא relaxation זמני; (ג) A0/FW הם הרף האמיתי. כל המשך דורש פרוטוקול קפוא חדש עם held-out טרי.
