# Stage A attempt log (Experiment 15)

- Attempt 1, 2027-01-01 19:28:47Z: killed by Muse's own 900s timeout
  (exit 124, 19:43:47Z), no raw file, no results seen. Infrastructure
  timeout, not scientific.
- Attempt 2, 2027-01-01 19:44:05Z, jobs=4: interrupted before any raw
  file, consistent with a VM restart ~21:57 IST. No raw, no results
  seen or analyzed.
- Attempt 3 (this run, task 714): same commit
  e03ef6144ba9f7c2cb660b8e621e2a57cbda29f9, same seeds, CPU jobs=4,
  EXP6B_SIMULATOR unset, simulator sha256
  0334a9fd4ebf53d67cd55127e52aae2b3fdfc7e9417c180a15ba16c719c1da20
  verified before the run, output to a new file
  raw_counters_exp15.json. Raw + sha256 + environment + this log +
  reading rules + integrity checker to Git before analysis. After a
  complete raw file there is no second run.
- Attempt 3 interrupted: VM restart, uptime 0 at 2027-01-02 02:24 IST,
  process SIGTERM, gates had passed, no raw file, no results seen.
  Restarted same commit/seeds under the same task 714 lease as a
  continuation (crash before complete file), detached process.
- Attempt 4 (detached restart 2027-01-02 02:25 IST): at the 02:45 IST
  board check no stage_a process existed and no raw file existed;
  gates had passed, no results seen. The detached process did not
  survive the end of that worker run.
- Attempt 5, 2027-01-02 02:47 IST: same commit/seeds under the same
  task 714 lease, managed background process (not detached), CPU
  jobs=4, output to the same new raw_counters_exp15.json (verified
  absent before start), hashes re-verified before the run.
- Attempt 5 completed 2027-01-02 03:06 IST (20 min): gates PASS,
  raw_counters_exp15.json written (136,948 bytes), sha256
  76d3f9d69e7129a675a01cf28cb3e067a2b9333575c376fce0d09b68a37651bf.
  No analysis before raw + hash are in Git.
