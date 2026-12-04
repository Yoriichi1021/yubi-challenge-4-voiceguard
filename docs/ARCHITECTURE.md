# Audit architecture

VoiceGuard streams independent call assessments through a bounded scheduler. The caller thread commits redacted results to an optional local SQLite ledger and emits ordered JSONL. A localhost-only static dashboard provides read-only review over the SQLite ledger and saved evidence JSON.

```mermaid
flowchart TD
  A[JSONL call records] --> B[Stream, parse, normalize]
  B --> C[Check identity, provenance and ordering]
  C --> D[Per-session policy verifier and FSM]
  P[Versioned JSON policy] --> D
  C --> E[Speaker-aware language detector]
  D --> F[Aggregate decisions and redact evidence]
  E --> F
  B --> G[Record-level processing errors]
  G --> H[Transactional SQLite writer]
  F --> H
  H --> I[JSONL results and reports]
  I -.-> J[Localhost read-only reviewer dashboard]
```

Ingestion owns record framing and bounded submission. Domain records retain source identifiers, timestamps, roles and normalization provenance. Validate trust at ingestion using configured origin bindings. Input assertions and transcript text are untrusted. Missing evidence, collisions or contradictory order must remain visible downstream. Isolate malformed records so subsequent lines can proceed.

The deterministic engine consumes normalized events and versioned policy. State machines track authentication, consent and terminal status per call/customer/session. The probabilistic detector examines speaker-attributed text and context. Feed both evidence sets to aggregation, preserve confirmed findings and the maximum applicable severity, and distinguish uncertainty, data quality and process errors. Redact sensitive content before persistence, reporting or logging.

The pipeline can run inline or use a ThreadPoolExecutor. Workers hold no SQLite connections. The main thread consumes futures in input order and writes results.

Policy IDs, schema versions and model/engine versions permit controlled extension and replay. New rules require fixtures and regression tests. Structured guarantees concern observed trusted evidence and stated source completeness. Transcripts alone cannot establish real-world identity, consent, production accuracy or upstream prevention.

## Release runtime

The Linux builder installs a non-editable distribution from the committed lock. The runtime copies its environment plus policy, synthetic inputs, the selected data-only model and historical and release verification evidence into `/app`. The wheel supplies the dashboard and Lab assets via `importlib.resources`. The sample runs as UID 10001 without network access and writes a fresh UUID-named ledger in a project-scoped Compose volume. It uses the same Phase 5 generator and oracle as the recorded benchmarks. Bootstrap publishes a verified model directory, while independent fits and evaluations write to `output/experiment`. [Release verification](../results/phase7/verification.json)

## Optional hybrid analysis

A hybrid pipeline initializes one selected detector and calls hybrid.audit_hybrid on each normalized call. The function runs audit_call, screens bounded speaker windows, appends redacted semantic findings and uses the existing aggregate function for final precedence. Missing model or untrustworthy ordering is visible in coverage. A separate operational rule refers unresolved detected customer attempts for review. The classifier has no access to authentication or consent state transitions. [Model details](MODEL_CARD.md)

## Implemented execution path

1. cli loads a complete Policy once. stream.frames bounds the binary input and drains oversized lines. stream.assess parses one frame and calls the per-call evaluator. Both audit_stream and the operational pipeline reuse these functions. Validation errors are local to a line.
2. validation.parse_call produces immutable domain.Call, Event, Turn and Fact records. Dates use UTC, monetary values use Decimal, and event and turn references survive normalization. Associated IDs and sources are checked before state updates.
3. engine.audit_call takes only a normalized Call and validated Policy. It groups by typed identifier, removes identical retransmissions, quarantines conflicts and orders remaining shared positions. The first ambiguous position bounds reliable prerequisite history. Each call gets its own lifecycle, grant state and fact index.
4. The event traversal applies explicit state transitions, dispatches enabled rules by type and configured event sets, and examines narrow whole-utterance evidence. Evidence emits fixed explanations and pseudonymous source references. aggregate combines all findings, and stream serializes the immutable Result. Structured confirmations survive coexisting partial coverage.
5. Callers can inspect events/turns in memory for additional authorized processing. Raw text, secret values and source IDs stay out of routine JSONL output. The dashboard reviewer displays redacted evidence and references only (`dashboard.py`, `reviewer.py`, `src/voiceguard/web/`), binding strictly to `127.0.0.1` with `Host` validation, strict CSP, explicit asset routes, and `storage.database(path, readonly=True)`. Resolving source references back to raw telemetry remains an authorized external reviewer responsibility.

Let n count events, turns and facts, f count findings and b represent input size. Hash indexes give expected constant-time identity, grant and fact lookups. Sorting normalized component hashes and temporal positions costs O(n log n); sorting findings costs O(f log f). Parsing and hashing also visit record bytes, including sorting object keys for canonical JSON (O(k log k) for a k-key metadata object). Event dispatch scans a fixed nine rule types. The temporal pass itself is linear apart from emitted findings and bounded text scans. There is no advertised presorted linear fast path. Memory is bounded per record by configured input limits plus O(n + f) working entries. With window W, the scheduler retains at most W unresolved calls, including completed futures waiting behind an earlier call. Memory is O(W times the configured per-record working bound) plus the model and SQLite buffers. Historical attempt and finding storage grows on disk. Index operations grow logarithmically with ledger size. Export holds one result and its findings at a time.

## Local persistence and recovery

SQLite schema 1 uses application_id 0x56474144 and user_version 1. Open an explicit local path with an existing parent. Empty databases initialize transactionally. Unknown versions and nonempty foreign schemas are rejected. Query opens with mode=ro. Writers enable WAL, synchronous=FULL, foreign keys and a five-second busy timeout. A local filesystem with working SQLite locking and durability is assumed.

| Table | Stored data and keys |
|---|---|
| runs | Integer run ID, UTC start/end, state, configuration JSON and final summary. |
| revision_claims | Composite primary key on pseudonymous call and explicit label reference, bound to the normalized revision. |
| audits | Audit ID primary key, call and revision index, UTC recording time, redacted result header and canonical SHA-256 covering header and ordered findings. The header retains configuration versions/fingerprints, coverage, processing status and decision. |
| findings | Audit foreign key and finding ID form the primary key. Unique position within audit preserves order. Indexed policy/audit pair supports review queries. |
| attempts | Run foreign key and one-based source line form the primary key. Time, outcome, pseudonymous call, decision, severity and processing status support review. Checks require either a canonical audit foreign key or a redacted failure payload. Indexes cover call and audit references. |

One BEGIN IMMEDIATE transaction binds any explicit revision, inserts the result under a unique audit ID, inserts every finding, and records the attempt. A matching key and canonical digest records a duplicate. A mismatching digest records an integrity conflict. The canonical record survives both. Source line, run and clock data are outside the comparison. Identical attempts are evaluated again to check reproducibility. Configuration changes can legitimately produce additional audits for the same call. See INPUT_SCHEMA.md for revision semantics.

Invalid input retains its line and diagnostic with null identity. Worker errors and transient model failures store attempt evidence only. Stable partial assessments, including abstention, can be canonical. Model failures retain the deterministic decision and findings. Conflicts retain confirmed evidence and suppress any candidate PASS. Later runs can retry straight from input. No automatic retries beyond SQLite's bounded lock wait. Process exit 0 means a completed input stream, including per-record failures. Inspect the outcomes. Fatal I/O exits 1, invalid configuration exits 2, and a handled interrupt exits 130.

Run start and finish use separate transactions. A record is acknowledged only after commit. Output failure may leave more durable attempts than emitted lines. On shutdown the pool cancels queued calls and joins active workers. An abrupt process exit can leave a running run with no summary. Its committed attempts establish the durable prefix. Replay starts a new run. SQLite, output files and upstream delivery do not share one distributed transaction. This demonstration consumes transcript/event telemetry. Live telephony and authenticated transport remain outside scope.

## Scheduling, query and instrumentation

One worker runs inline by default. With 2–16 workers, an ordered deque holds at most max_in_flight futures (1–256, default twice the worker count). Submission stops at the window until the oldest result is consumed. A slow head can delay output. A sparse stdin stream that must acknowledge each delivered line should use one worker or a window of one. Each call owns its FSM and semantic context. Batches of 1–64 windows stay within a single call. The per-run detector is reused with serialized predict access, and native numerical thread limits are set to one for the hybrid CLI process. Run separately configured hybrid pipelines in separate processes when independent native thread settings are needed.

query returns attempt history in (run_id,source_line) order with complete findings. Filters combine by AND. A policy filter matches any finding, including redacted failure evidence. Severity refers to the overall result. Filters use bound SQL parameters. Filter options and incremental workflow are in README.md.

On a completed persistent run, received = valid + invalid = outcomes = emitted. Audited = stored + duplicate. Outcomes = audited + processing_errors. Invalid, worker_error, semantic_error, revision_conflict and integrity_conflict classify unsuccessful outcomes. PASS/REVIEW/VIOLATION count non-null decisions across all attempts, including replays and surviving confirmations on failures. Persistence failures are separate fatal events. After a fatal error received can include unfinished submissions.

The Phase 5 harness calls this same production path with a real file sink and SQLite connection. Outside the timed interval it creates seeded inputs and independently reconciles every attempt against an event-scenario oracle and a read-only query export. Exact latency samples live in the benchmark process. For reporting, count attempts for ingestion health, distinct audit IDs for versioned assessments and distinct call IDs for logical calls. Findings supply the policy-level evidence. [Benchmark boundaries and reproduction](BENCHMARKS.md)

All durations use perf_counter. Pipeline elapsed includes runtime/model setup, run creation, input through flushed output and worker teardown. It excludes CLI startup, DB opening and final summary commit. Queue seconds run from submission to worker start. Evaluation covers parsing and both verifiers. Write seconds include serialization, lock waits, inserts and commit. Latency runs from receipt of a framed record through ordered commit, before JSONL emission. Totals can overlap across workers. The production process keeps totals, counts and maximum latency. An optional observation callback supports separately collected distributions. The Phase 4 comparison additionally timed the entire CLI child process. [Measured runs and their conditions](../results/phase4/systems.json)

## Interactive Audit Lab

The browser sends one call to the loopback HTTP handler. A nonblocking admission lock spans the bounded body read and evaluation. The first admitted request loads the closed numeric model from the fixed release resource and verifies both IDs against Phase 3 evidence. The CLI per-record assessor validates the wire format with tighter Lab admission limits, canonicalizes the revision, and invokes the operational hybrid evaluator. Ordinary schema failures return HTTP 422 with the production diagnostic. Model failure preserves deterministic findings and reports partial coverage. The response carries the full production result and only unambiguous request-local turn/event positions. No SQLite connection or transcript log participates in a Lab audit. The browser invalidates the displayed result on edit and ignores superseded replies.

Engineering evidence retains the Phase 6 projection and selects the newest valid native suite from the fixed Phase 7B, 7A and 7 verification files. The dashboard displays the selected source. Historical model accuracy, benchmark measurements and projections retain their original provenance.
