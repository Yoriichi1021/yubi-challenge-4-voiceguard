# Release verification in progress

The P07 correction passed 226 tests with 94% combined coverage. On the same 1,000 inputs the corrected and baseline decisions and logical findings agree. Next gate: time the clean implementation export, verify independent Windows/Linux installs and browser, then finalize report and freeze. See [evidence](../results/phase7c/verification.json).

# Phase 7B release verification

Phase 7B adds lab.py for bounded admission, synthetic inputs and per-request reference resolution, lab.js for the isolated editor, test_lab.py for independent HTTP and hybrid regressions, and results/phase7b/verification.json for the current suite and release evidence. Historical state and frozen inputs remain intact. The full native suite passed 202 tests at 94%. Fresh, non-editable Windows and Linux installations each passed all 202 tests. The final application took 55.633 seconds from an empty builder cache, 7.037 seconds cached, and 5.055 seconds using the existing image. All three reconciled 100 calls and exited 0. Desktop/mobile browser checks exercised actual submissions, error recovery, Engineering evidence and Explorer navigation. A generated sample ledger's long filename clipped the mobile header. The final CSS truncates the header label and keeps the full source on Welcome. Final export timing and packaging results are recorded in the linked release evidence.

Resume any separately authorized Phase 8 work from the local Phase 7B checkpoint. The candidate still needs an accessible repository URL, coordinator guidance on the tracked SHA and the release freeze. Fallback tag `phase7-verified-release` resolves to `7060a2e`. [Phase 7B evidence](../results/phase7b/verification.json)

# Historical handover after Phase 7A

Phase 7A usability enhancements are verified and committed on `phase7-ui-enhancement` (branched from `phase7-verified-release` `7060a2e`). All 181 tests passed at `94%` combined branch/statement coverage; `smoke`, `mixed`, and `daily` passed live browser and HTTP checks with unchanged SHA-256 ledger checksums. Phase 7B (Interactive Audit Lab backend + UI integration, `/api/evidence` latest-verification update, and final Docker build/sample re-verification) awaits Codex authorization.

## Phase 7A frontend architecture & Phase 7B handover

- **Frontend architecture & navigation (`src/voiceguard/web/`)**: Single-page vanilla HTML/CSS/JS reviewer (`index.html`, `dashboard.css`, `dashboard.js`, `mark.svg`) with strict CSP (`default-src 'self'`), zero external CDNs/frameworks, and DOM-only construction (no `innerHTML`/`outerHTML`, enforced by `tests/test_dashboard.py`). Grouped sidebar navigation covers **Get started** (`#welcome`, `#policies`), **Monitoring** (`#overview`, `#explorer`, plus `#detail` highlighting `explorer`), and **Information** (`#engineering`, `#help`). Explorer retains `lastExplorer` and a per-filter in-memory `explorerHistory` cursor stack for `First`/`Previous`/`Next` keyset pagination (25 rows/page).
- **Existing API contracts (unchanged)**:
  - Static assets: `/`, `/dashboard.css`, `/dashboard.js`, `/mark.svg` (`dashboard.py` `ASSETS` allowlist).
  - Read-only JSON APIs (`storage.database(path, readonly=True)`): `/api/overview`, `/api/audits` (`decision`, `severity`, `policy`, `run`, `search`, `cursor`, `unresolved`), `/api/detail` (`run`, `line`, `offset`), and `/api/evidence`.
- **Suggested integration point for Phase 7B Interactive Audit Lab**:
  - Add a dedicated `#lab` view under **Monitoring** in `index.html` and `dashboard.js` alongside a new explicit JSON POST endpoint in `dashboard.py` (for example `/api/audit` with Host/Origin checks, payload size bounds matching `config/policies.json`, and read-only policy/model invocation via `validation.parse_call` + `engine.audit_call` / `hybrid.audit_hybrid` without mutating the opened historical SQLite ledger). Display real turn-by-turn conversation and event timelines only for user-submitted lab payloads (never fabricating historical transcripts).
- **Remaining Phase 7B backend & verification work**:
  - Implement Interactive Audit Lab backend endpoint and UI view.
  - Update `/api/evidence` (`reviewer.engineering()`) to expose latest verified suite results cleanly (currently reads `results/phase6/verification.json`; Phase 7A explicitly labeled the displayed phase without hardcoding Phase 7 counts in JS).
  - Re-run `docker compose up --build --exit-code-from sample` after Phase 7B changes to verify the `<180 s` cold build/run timing against the final release tree (the `126.201 s` measurement on `7060a2e` is historical).
  - Review and finalize `SUBMISSION.md` (currently untouched at 635 words from `7060a2e`).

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
