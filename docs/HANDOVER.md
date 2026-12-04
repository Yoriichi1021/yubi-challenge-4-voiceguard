# Resume VoiceGuard after Phase 6

Phase 6 is verified and committed on branch `phase6-dashboard-recovery`. The 179-test locked suite passed with 92% combined branch/statement coverage (`reviewer.py` 96%, `dashboard.py` 92%). `smoke`, `mixed`, and `daily` ledgers were verified read-only and remain unchanged. Phase 7 (Docker packaging, timed <3-minute sample command, and final submission preparation) awaits candidate authorization. Do not merge `phase6-dashboard-recovery` into `master` without review.

Phase 5 is verified. All 100,000 distinct daily calls reconciled. The 171-test suite passed with 91% combined coverage. Compact evidence is in results/phase5 and local raw artifacts are in output/phase5. Phase 6 requires separate authorization.

Start with AGENTS.md, MASTER_SPEC.md, PROJECT_STATUS.md, this file and IMPLEMENTATION_PLAN.md. Inspect the local checkpoint with `git log -1` and `git status -sb`.

Reuse .tools/bin/uv.exe, .venv and the lock. Run commands from the repository root. README.md contains the exact locked setup, audit and query commands. The frozen model is available in output/semantic in this workspace. A fresh checkout must bootstrap it using the documented train command. Phase 3 evidence under results/phase3 remains original. Do not refresh it to measure the operational safeguard.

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

## Phase 6 dashboard packaging notes for Phase 7

- Launch command: `.\.tools\bin\uv.exe run --locked python -m voiceguard dashboard --database output/phase5/smoke/audit.sqlite --port 8080`, then open `http://127.0.0.1:8080/`.
- Static web assets are packaged under `src/voiceguard/web/` (`index.html`, `dashboard.css`, `dashboard.js`, `mark.svg`) and loaded via `importlib.resources.files("voiceguard").joinpath("web")`. Ensure `pyproject.toml` / `uv_build` includes `src/voiceguard/web/*` in wheel/container installs and that `/api/evidence` can locate `results/` relative to the container working directory (or copy `results/phase3`–`results/phase6` into the runtime image workdir).
- Remaining dashboard limitations: localhost-only unauthenticated demo interface (`127.0.0.1`), synthetic-data engineering evidence, no production identity/transcript de-pseudonymization mapping, and `overview` aggregates scan the full ledger (~1.14 s on the 100k-call `daily` ledger, cached once per page session in the browser).

## Release boundary

Docker validation, timed release command, final submission and coordinator SHA clarification remain later gates (Phases 7–8). Operational deadline is 5 December 2026 at 14:00 IST. See PROJECT_STATUS.md for final verification.
