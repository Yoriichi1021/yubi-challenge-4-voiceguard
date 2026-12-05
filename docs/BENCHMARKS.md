# VoiceGuard full-system benchmarks

**The historical Phase 5 run of 100,000 distinct valid calls completed in 347.699 s (5 min 47.7 s), or 287.61 calls/s**, through the full hybrid pipeline with durable SQLite and flushed JSONL. All 100,000 results matched their expected confirmed policies and read-only exports. [Daily measurement](../results/phase5/daily.json)

| Selected hybrid configuration | Elapsed s | Calls/s | Commit latency p50 / p95 / p99 ms | Peak working set | Peak in flight |
|---|---:|---:|---|---:|---:|
| 10,000 unique calls | 35.840 | 279.02 | 2.64 / 5.99 / 19.02 | 120.0 MiB | 1 |
| 100,000 unique calls | 347.699 | 287.61 | 2.61 / 5.60 / 23.23 | 122.6 MiB | 1 |

The daily run stored 16,145 PASS, 52,892 REVIEW and 30,963 VIOLATION. It emitted 100,000 valid records, with zero duplicates, invalid records, processing errors or persistence failures. SQLite contained 100,000 attempts, 100,000 canonical audits and 237,616 findings. Integrity check returned `ok` and foreign-key check returned zero rows. The closed database occupied 455.15 MiB. The WAL was 4.09 MiB before final close and absent afterward, with 1,000-page auto-checkpointing.

Of the 100,000 calls, 32,087 concerned verified, late or expired identity; 26,816 concerned granted, wrong-scope or revoked consent; 21,999 concerned matching, discrepant or missing balances; 12,203 involved refused or unresolved bypass attempts; 6,895 contained multiple confirmations. The 142,048,606-byte input held 423,458 turns (2–12 per call) and 364,458 events. Means were 144.48 transcript characters and 3.64 events per call, 207.45 encoded bytes per event. Input SHA-256 was `74921a58066fe917deab7814809e603546258ddc1a5599526fa81a40508352a1`. The daily JSON includes the count for each individual scenario.

## Method

Generator `calls-1`, seed 509, combines 12 weighted event scenarios with fictional customer, agent and session identities, dialogue pairs, financial amounts and variable follow-ups. Customer and agent identities can recur across calls. Each capacity record has a distinct call and session. The generator reuses versioned event fixtures and writes an independent expected set of confirmed policy IDs for each line from the scenario definition. The comparison checks the exact set, the resulting violation precedence, identity and attempt outcome. Language concerns, ambiguous replies and refusals exercise the frozen hybrid model. Its independent accuracy results remain in the [model card](MODEL_CARD.md).

Each invocation starts a fresh locked Python process, generates the corpus on disk, then times policy loading, opening a fresh WAL/FULL SQLite database, cold hybrid imports/model loading, binary JSONL intake, validation, inference, aggregation, per-record durable commits, flushed JSONL output, run-summary commit and file/database close. One run per configuration on Windows 11 x64, i7-1360P, 16 logical processors, 15.65 GiB visible RAM, CPython 3.11.9, uv 0.13.12 and SQLite 3.45.1. Hybrid sampled both OpenBLAS pools and OpenMP at one native thread. No OS cache reset. Interpreter startup, corpus generation and post-run verification are outside the monotonic wall clock.

Per-call latency starts after line framing and ends after the SQLite commit. It includes queueing, input validation, inference and any wait for earlier records. It excludes upstream arrival, framing and subsequent JSONL output. The benchmark observer retains one double per attempt and computes nearest-rank percentiles after timing. Peak memory is the OS lifetime high-water working set of the Python process, including native libraries, generation and latency samples, captured before sorting and reconciliation. It excludes other processes and filesystem cache. The production observer is optional.

After close, a read-only connection reconstructs **every** emitted row, including ordered findings, from the ledger. The runner checks each against JSONL and the oracle, reconciles distinct call IDs, table counts and stored summary, runs SQLite integrity and foreign-key checks, and hashes the output. WAL sizes are endpoint observations. Each result JSON includes configuration, environment, hashes, counters and full-precision timings.

## Controlled comparison

| 1,000 identical calls, fresh ledger per run | Wall s | Calls/s | Commit latency p50 / p95 / p99 ms | Peak MiB | In flight |
|---|---:|---:|---|---:|---:|
| Deterministic, inline | 0.938 | 1,065.6 | 0.78 / 1.26 / 2.68 | 27.1 | 1 |
| Hybrid, inline, one turn per prediction | 8.379 | 119.3 | 5.98 / 15.92 / 22.50 | 120.1 | 1 |
| Hybrid, inline, up to 64 turns per prediction | 3.639 | 274.8 | 2.42 / 4.62 / 7.72 | 120.3 | 1 |
| Hybrid, two workers, same batching | 3.826 | 261.4 | 10.56 / 19.21 / 28.09 | 120.7 | 4 |

Within-call batching gave **2.30×** the single-turn sequential throughput. The existing inline default was 1.05× as fast as the threaded configuration at batch 64. All three hybrid exports had the same SHA-256 and 181 PASS, 504 REVIEW, 315 VIOLATION. Deterministic-only produced 598/87/315. The separate 1,000-call cProfile run spent 4.77 s cumulatively in prediction, including 3.98 s in 3,000 TF-IDF transforms. The writer took 1.74 s, including 1.15 s in SQLite connection context exits. These nested, instrumented times identify costs. The throughput table uses unprofiled runs. The evidence supports keeping existing batching and transaction semantics. [Profile](../results/phase5/profile.json)

Mixed stress used four workers, a bounded window of seven, 100 unique calls, nine replays per call and 20 malformed lines. All 1,020 attempts reconciled in 3.887 s. It recorded 900 duplicates, 20 expected invalid outcomes and 180/500/320 attempt decisions. Every valid replay reproduced its canonical result. The separate 100-call smoke run also reconciled. [Mixed evidence](../results/phase5/mixed.json) · [Smoke evidence](../results/phase5/smoke.json)

## Capacity and limits

The official daily average is 1.1574 calls/s. Measured throughput was **248.49×** that rate and **24.85×** the 11.5741 calls/s average for one million daily calls. At the measured rate, 100,000 calls take 347.7 s, observed here. One million would take **3,477 s (57 min 57 s)** and roughly 4.77 GB of ledger space if throughput, bytes per call and mix held constant. The million-call run was not executed. The projection excludes JSONL storage, retention, backups and reviewer service time. [Calculated comparisons](../results/phase5/comparison.json)

On the daily run, the inline worker spent 197.54 s evaluating calls and 141.99 s serializing and committing records. Profiling at 1,000 calls identified feature transforms as the largest component of evaluation. The 10k-to-100k step increased p99 durable latency from 19.02 to 23.23 ms. This experiment did not isolate a cause for the tail. Longer transcripts would increase transformation work; higher writer contention or slower storage could move the limit to durable commits.

At the observed mix, 52,892 daily REVIEW cases imply about 2,204 referrals per hour averaged over a day, or 528,920 referrals per million calls. Even one minute per referral would require about 882 reviewer-hours per 100,000 calls, before handling confirmed violations. These are staffing illustrations from a risk-enriched corpus. Production referral rates and handling times need field measurement.

These runs consumed a ready file of short English calls on one host. Traffic bursts, simultaneous live sessions, ASR noise, ingestion delays and production distributions were unmeasured. The in-process window backpressures the file reader; excess live arrivals would need upstream buffering. If field measurements warrant scaling, partition by call across independent workers, cap queues, test cross-call inference batching against ordered failure recovery, and monitor writer latency before partitioning the ledger. Authenticate telemetry producers and prioritize reviewer queues by severity and age. These are proposed production changes.

## Reproduction commands

From the repository root use the locked environment and frozen files in `output/semantic`. On a clean checkout, use the README's `bootstrap` command. It validates the parameter and settings fingerprints against the tracked training evidence. The existing workspace already has these files.

```powershell
$uv = '.\.tools\bin\uv.exe'
$bench = 'results/phase5/benchmark.py'
$runs = 'output/reproduction'
& $uv run --locked python $bench --size 100 --directory "$runs/smoke"
& $uv run --locked python $bench --size 1000 --mode deterministic --directory "$runs/deterministic"
& $uv run --locked python $bench --size 1000 --batch-size 1 --directory "$runs/unbatched"
& $uv run --locked python $bench --size 1000 --directory "$runs/inline"
& $uv run --locked python $bench --size 1000 --workers 2 --directory "$runs/threaded"
& $uv run --locked python $bench --size 1000 --profile --directory "$runs/profile"
& $uv run --locked python $bench --size 100 --mixed --workers 4 --max-in-flight 7 --directory "$runs/mixed"
& $uv run --locked python $bench --size 10000 --directory "$runs/scale"
& $uv run --locked python $bench --size 100000 --directory "$runs/daily"
& $uv run --locked python results/phase5/compare.py --runs $runs --output "$runs/comparison.json"
```

On another supported host with the pinned interpreter and uv on PATH, the daily command is `uv run --locked python results/phase5/benchmark.py --size 100000 --seed 509 --directory output/reproduction/daily`. Each directory must be new. Use `--database` and `--output` to place fresh artifacts on specific volumes. In mixed mode, `--size` counts unique valid calls. Machine evidence is archived under [results/phase5](../results/phase5/).


## Corrected operational release

The paired 1,000-call, seed-509 runs used the same input digest, default inline worker and fresh SQLite ledgers. Wall time was 3.750 s on the previous release and 3.723 s on the corrected release. All 1,000 structured expectations and logical findings agreed. There were 181 PASS, 504 REVIEW, 315 VIOLATION and zero processing or persistence failures in each run. The rule-version change produced 1,000 new hybrid IDs while preserving all deterministic IDs. The 0.027 s difference is within the variation possible in a single pair. The synthetic generator does not estimate operational false-positive rates. [Paired measurements](../results/phase7c/comparison.json)
