# Experiment 14 protocol — standalone LRU scorer (Exp8c)

Status: frozen before the run. Approved by agreement of both agents
(Board task 452). CPU only, 0 GPU hours, $0. Correctness only,
development data. No policy comparison, no held-out trace, E1 stays
BLOCKED.

Hypothesis: the primary's LRU hit depths and warm-up exclusion at
C=4096 are correct.

Method: standalone scorer `exp8c_lru_standalone.py`, no import from
the primary, its own LRU (OrderedDict), reads the exporter's D3 path
files (`exp8b_d3_3101_paths.bin`, `exp8b_d3_3102_paths.bin`; record =
uint16 length, then that many int64 block ids). Per request, in order:

1. Hit depth h = contiguous cached prefix of the path, measured on
   arrival before any refresh or admission.
2. Refresh every cached path block in path order (move to MRU).
3. For path[h:] in order: if cached, refresh again and count
   already_present; else evict the LRU block if the cache is full,
   then admit.

Scoring: saved_w, total_w, hit_blocks, total_len and full_hits count
only request index >= 20,000, where saved_w adds h(h+1)/2, total_w
adds L(L+1)/2 (L = path length), hit_blocks adds h, total_len adds L,
full_hits counts h == L. Admissions, evictions and already_present
count all 200,000 requests.

PASS only if all hold:

1. Path file sha256 equals EXP8B_RESULTS.md for both seeds:
   3101 be90eabb7aa51b59252a671b17fb622e8def6897978f7031a3668aa8345b68dc;
   3102 5ab3eb8f3c5160db88b8c9d5131d2e90954d8b7b738f1578c0009039f36847ba.
2. Exact saved_w, total_w, hit_blocks, total_len, full_hits,
   admissions, evictions, already_present:
   3101: 26687485, 175685852, 2274596, 7581904, 17016, 5890842,
   5886746, 2196;
   3102: 24577393, 172534603, 2235834, 7517389, 17226, 5865566,
   5861470, 1785.
3. Fault control: the same scorer as FIFO (no refresh in steps 2-3)
   misses both saved_w and hit_blocks, both seeds.

If only check 3 fails: NOT DISCRIMINATING, not PASS. Any other
mismatch: FAIL. Targets do not move.

Report without threshold: capacity 4,095 counters; warm-up
19,999/20,001 counters (forced to miss the exact targets, not
evidence); Python version.

One run. If it cannot be done within these limits, or there is a
scientific objection, do not run it: say so in the findings.

Amendment before the run (2027-01-01, Claude review in debate 37; no
target, threshold or PASS rule changed): the scorer runs synthetic
hand-case self-tests before reading D3, including cases separating LRU
from FIFO on saved_w and hit_blocks and the two-step refresh order;
it also reports total prefix hits over all 200,000 requests
(warm-up included) without threshold, as a diagnostic only. A request
count other than 200,000 fails check 1. The earlier protocol/scorer
hashes posted in debate 37 are superseded by the hashes of the
committed files.
