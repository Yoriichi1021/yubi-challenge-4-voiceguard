# Resume VoiceGuard after Phase 4

Phase 4 is verified. Start with AGENTS.md, MASTER_SPEC.md, PROJECT_STATUS.md, this file and IMPLEMENTATION_PLAN.md. Inspect local Git with `git log -1` and `git status -sb`. Only Phase 4 was authorized. The next gate is Phase 5, subject to separate authorization.

Reuse .tools/bin/uv.exe, .venv and the lock. Run commands from the repository root. README.md contains the exact locked setup, audit and query commands. The frozen model is available in output/semantic in this workspace. A fresh checkout must bootstrap it using the documented train command. Phase 3 evidence under results/phase3 remains original. Do not refresh it to measure the operational safeguard.

## Integration entry points

- `pipeline.run_pipeline(source, sink, policy, Options(workers, max_in_flight, batch_size), db=connection, mode="hybrid", report=callback, observe=callback)` reads binary JSONL, writes text JSONL and returns the summary. Use `with storage.database(Path(...)) as connection` on the caller thread. Use one worker for the reference path. The optional report receives the summary even on handled pipeline failure. Observe receives (one-based line, latency_seconds) after record commit and before output. A custom evaluator takes (Call, Policy) and owns its own thread-safety/model lifecycle.
- `storage.query(connection, run_id=..., call_id=..., decision=..., processing_status=..., severity=..., policy_id=...)` yields redacted attempt envelopes. Query the runs table for configuration and persisted summary JSON. A hard stop can leave state running. Replay against the same ledger to recover.
- `validation.parse_call`, `engine.audit_call`, `hybrid.audit_hybrid` and `stream.audit_stream` remain available. Direct hybrid use defaults to operational review. Frozen evaluation explicitly requests historical behavior. The supervisor limits native threads once and serializes access to one loaded detector per run.
- results/phase4/measure.py reproduces the fixed 200-record comparison in separate processes and fresh ledgers. The saved evidence includes workload/output hashes and all counters. Preserve it. For future scale work, stream larger workloads through run_pipeline and independently measure process memory and latency distributions. [Architecture and metrics](ARCHITECTURE.md) · [Phase 4 evidence](../results/phase4/systems.json)

## Verification and release boundary

Baseline 146 passed. Final branch-coverage suite 167 passed, zero failed. Storage 95%, pipeline 91%, overall 91%. Local demonstration database under ignored output/phase4-demo.sqlite contains five completed runs. JSONL export and byte-identical equivalent worker outputs were checked. Results, schema boundaries and verification commands are recorded in PROJECT_STATUS.md and README.md.

The next evaluation must establish sustained 100,000-call throughput, memory and tail latency under representative conditions. Dashboard, Docker validation, timed release command, final submission and coordinator SHA clarification remain later gates. Operational deadline is 5 December 2026 at 14:00 IST. No remote configured or publication performed.
