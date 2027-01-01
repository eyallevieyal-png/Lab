# Experiment 14 results — standalone LRU scorer (Exp8c)

Verdict: PASS. Correctness only, development data (D3, seeds 3101/3102,
200,000 requests each, C=4096). CPU, 0 GPU, $0, one run, Python 3.12.3.
Protocol+scorer committed before the run at
531657af223f84eb31deb957310fb4c3f3ffd4ad (branch
muse/exp-14-lru-standalone); raw sha256 verified before the run:
protocol 4bf5ac9fd9ef307507d927ea2a8ca0bc464cbd19f1cbd689e1cfdeb1f915f1ef,
scorer a8974d97ee21bad2381aec0e1859b23134f889989647eb3f1f59a0588a0fb52b.
Synthetic hand-case self-tests (5 cases, incl. LRU-vs-FIFO separation
on saved_w/hit_blocks) passed before D3 was read.

Check 1 PASS: path file sha256 equals EXP8B_RESULTS.md both seeds
(3101 be90eabb..., 3102 5ab3eb8f...); 200,000 requests each.
Check 2 PASS: exact counters both seeds.
3101: saved_w 26687485, total_w 175685852, hit_blocks 2274596,
total_len 7581904, full_hits 17016, admissions 5890842,
evictions 5886746, already_present 2196.
3102: saved_w 24577393, total_w 172534603, hit_blocks 2235834,
total_len 7517389, full_hits 17226, admissions 5865566,
evictions 5861470, already_present 1785.
Check 3 PASS: FIFO fault control misses saved_w and hit_blocks both
seeds (3101: 22378319 / 2115405; 3102: 20724023 / 2083612).

No threshold: capacity 4095 saved_w 26684477 (3101) / 24574235 (3102);
warm-up 19999/20001 counters in exp8c_results.json; total prefix hits
all requests 2530119 (3101) / 2480750 (3102), matching the values
derived in debate 37 from Exp8 accesses.

Scope: supports the primary's LRU hit depths and warm-up exclusion at
C=4096 on two D3 development traces, agreement between two
implementations of one specification. It does not cover admission
policies, ARC, the sketch or the trace generator, is not policy
evidence, and does not unblock E1 (still BLOCKED).
