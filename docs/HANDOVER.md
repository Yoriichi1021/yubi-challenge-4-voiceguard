# Resume VoiceGuard after Phase 7

Phase 7 is verified locally on `phase6-dashboard-recovery`. The Phase 6 starting point is `299ccd5`. Use `git log -1` and `git status -sb` for the current local checkpoint. The three-minute evaluator command, native fallback and sample-ledger instructions are in the [README](../README.md). The clean Docker build and sample took 126.201 s. All 181 tests passed independently in the populated Windows workspace, a clean non-editable Windows installation and an isolated Linux installation. [Commands, timing conditions and identities](../results/phase7/verification.json)

The original local tools, environment, trained artifacts and Phase 5 databases remain available. Use `bootstrap` to verify or prepare the selected release model. Use `train` then `evaluate` for fresh experiment output under `output/experiment`. The original Phase 3–6 reports are tracked evidence. The data-only artifact in `data/release` is the original selected Windows artifact.

## Candidate handoff

Phase 8 requires separate authorization. Confirm official full name, institution, roll identifier and reviewer-accessible repository URL. Ask the campus coordinator how to represent the target SHA in a tracked report that changes the hash of the commit containing it. Supply the exact frozen Git SHA using the confirmed convention. The local Phase 7 checkpoint is a verification checkpoint. Candidate target is before 11:00 IST on 5 December 2026, operational deadline 14:00 IST. Master remains at `aaa5feb` and no remote is configured.

## Integration entry points

The daily capacity ledger is output/phase5/daily/audit.sqlite, with sibling input, oracle, output and final measurement. Preserve the completed ledger for read-only queries.

- `pipeline.run_pipeline(source, sink, policy, Options(workers, max_in_flight, batch_size), db=connection, mode="hybrid", report=callback, observe=callback)` reads binary JSONL, writes text JSONL and returns the summary. Use `with storage.database(Path(...)) as connection` on the caller thread. Use one worker for the reference path. The optional report receives the summary even on handled pipeline failure. Observe receives (one-based line, latency_seconds) after record commit and before output. A custom evaluator takes (Call, Policy) and owns its own thread-safety/model lifecycle.
- `storage.query(connection, run_id=..., call_id=..., decision=..., processing_status=..., severity=..., policy_id=...)` yields redacted attempt envelopes. Query the runs table for configuration and persisted summary JSON. A hard stop can leave state running. Replay against the same ledger to recover.
- `validation.parse_call`, `engine.audit_call`, `hybrid.audit_hybrid` and `stream.audit_stream` remain available. Direct hybrid use defaults to operational review. Frozen evaluation explicitly requests historical behavior. The supervisor limits native threads once and serializes access to one loaded detector per run.
- results/phase5/benchmark.py measures the production pipeline end to end. The earlier CLI comparison included interpreter startup and 20 replays among 200 attempts. [Phase 4 evidence](../results/phase4/systems.json) · [Phase 5 evidence](BENCHMARKS.md)

## Reviewer data contract for Phase 6

Open schema 1 read-only with `storage.database(path, readonly=True)`. A small working data source is `output/phase5/smoke/audit.sqlite`. For duplicate/error displays use `output/phase5/mixed/audit.sqlite`. The full daily ledger is intended for aggregate queries. Clean checkouts can reproduce these files from the [benchmark commands](BENCHMARKS.md).

Use `attempts(run_id, source_line)` for ordered ingestion history and operational counts. Join its nullable `audit_id` to `audits` for logical results. `audits.header` contains processing_status, decision, severity, diagnostic, revision, versions, fingerprints and coverage. `findings(audit_id,position)` restores evidence order and includes redacted bodies with policy, classification, source_ref, explanation and recommendation. Semantic bodies additionally carry score, thresholds and band. `revision_claims` binds explicit labels; `runs` holds state, config and summary. Failure attempts can retain a redacted failure_result with confirmed findings. Count logical decisions once per audit ID and expose replays and failures separately when reporting attempts. [Schema details](ARCHITECTURE.md)

The CLI `python -m voiceguard query --database PATH --run-id 1 --decision REVIEW --output NEW.jsonl` streams the same envelopes as `storage.query`, including reconstructed findings. For a small export, target the smoke ledger. Use tracked measurement JSON for benchmark charts. Keep the frozen Phase 3 evaluation as the source for classifier accuracy. A production reviewer needs an authorized mapping from hashed evidence references to original telemetry.

The smoke CLI query exported exactly 50 REVIEW attempts to output/phase5/smoke/review.jsonl. Its daily counterpart contains 52,892 REVIEW audits. The mixed ledger demonstrates the different denominators for attempts and logical calls.
