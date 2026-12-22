# T4 on Lightning AI, 2026-12-22 — notes added when saving

Evidence class: `preliminary_hardware` (Tesla T4). NOT H100 evidence.
Archive sha256: fb01a0efe9b077b1571e9f604705102d78007c4e198ca309f80c36788e50e67d (sanitised repack: only the account-balance line of README_T4.txt changed; original archive sha256 26e01ee3e565baf6d842a1160c413642ff5884fd1b1cfe2eaab4365967a96fcf) (verified on receipt).
Report numbers spot-checked against the archive: link, hit/miss TTFT, prefix-cache counters (584144 queries / 520192 hits) match.
Secret/credential scan of the archive: none found; serial/UUID filtered.

Caveats found when checking (not in the original report):
1. phase_shift TTFT median: report says 0.08259 s, traces.log says 0.08321 s. Raw JSON has no TTFT field in its scalar summary; reconcile before citing.
2. The trace setup cannot discriminate eviction policies: Qwen2.5-1.5B KV is ~28 KiB/token, so 16 sessions x 2048 tokens is ~0.9 GiB, far below the KV pool. Near-100% hits would be expected under any policy. The ~89% aggregate hit rate is not a per-scenario H-HIT result. A valid H-HIT test needs the KV pool constrained (e.g. --num-gpu-blocks-override) so sessions exceed capacity.
3. Link: 6.26 GB/s H2D here vs ~1-2 GB/s in the earlier Colab T4 run (EXP-HW-T4-001). Different hosts; both are far below the simulator's 64 GB/s Gen5 assumption.
4. Roofline here uses a one-layer GEMV proxy, not the full model; ratio 0.679 is a proxy result.
