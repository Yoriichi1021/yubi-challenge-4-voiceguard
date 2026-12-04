# Audit architecture

The implemented sequential path covers validation, deterministic verification, optional hybrid inference and JSONL export. Storage, parallel workers and dashboard remain planned.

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
  I --> J[Reviewer dashboard]
```

Ingestion owns record framing and bounded submission. Domain records retain source identifiers, timestamps, roles and normalization provenance. Validate trust at ingestion using configured origin bindings. Input assertions and transcript text are untrusted. Missing evidence, collisions or contradictory order must remain visible downstream. Isolate malformed records so subsequent lines can proceed.

The deterministic engine consumes normalized events and versioned policy. State machines track authentication, consent and terminal status per call/customer/session. The probabilistic detector examines speaker-attributed text and context. Feed both evidence sets to aggregation, preserve confirmed findings and the maximum applicable severity, and distinguish uncertainty, data quality and process errors. Redact sensitive content before persistence, reporting or logging.

Plan independent call workers with bounded queues/backpressure and a serialized SQLite writer. Commit each logical audit and its findings atomically under a unique revision/configuration identity. On failure roll back or retry using the same key. Measure contention and memory before changing execution primitives. Export machine-readable results independently from the static reviewer UI.

Policy IDs, schema versions and model/engine versions permit controlled extension and replay. New rules require fixtures and regression tests. Structured guarantees concern observed trusted evidence and stated source completeness. Transcripts alone cannot establish real-world identity, consent, production accuracy or upstream prevention.

## Optional hybrid analysis

The CLI initializes one selected detector and calls hybrid.audit_hybrid on each normalized call. The function runs audit_call, screens bounded speaker windows, appends redacted semantic findings and uses the existing aggregate function for final precedence. Missing model or untrustworthy ordering is visible in coverage. Customer attempts are informational. The classifier has no access to authentication or consent state transitions. [Model details](MODEL_CARD.md)

## Implemented execution path

1. cli loads a complete Policy once. stream.audit_stream frames bytes from a binary reader and yields a result with a one-based source_line. Validation errors are local to a line.
2. validation.parse_call produces immutable domain.Call, Event, Turn and Fact records. Dates use UTC, monetary values use Decimal, and event and turn references survive normalization. Associated IDs and sources are checked before state updates.
3. engine.audit_call takes only a normalized Call and validated Policy. It groups by typed identifier, removes identical retransmissions, quarantines conflicts and orders remaining shared positions. The first ambiguous position bounds reliable prerequisite history. Each call gets its own lifecycle, grant state and fact index.
4. The event traversal applies explicit state transitions, dispatches enabled rules by type and configured event sets, and examines narrow whole-utterance evidence. Evidence emits fixed explanations and pseudonymous source references. aggregate combines all findings, and stream serializes the immutable Result. Structured confirmations survive coexisting partial coverage.
5. Callers can inspect events/turns in memory for additional authorized processing. Raw text, secret values and source IDs stay out of routine JSONL output. The future reviewer must resolve references against the matching input revision.

Let n count events, turns and facts, f count findings and b represent input size. Hash indexes give expected constant-time identity, grant and fact lookups. Sorting normalized component hashes and temporal positions costs O(n log n); sorting findings costs O(f log f). Parsing and hashing also visit record bytes, including sorting object keys for canonical JSON (O(k log k) for a k-key metadata object). Event dispatch scans a fixed nine rule types. The temporal pass itself is linear apart from emitted findings and bounded text scans. There is no advertised presorted linear fast path. Memory is bounded per record by configured input limits plus O(n + f) working entries. Only the current line and its result are needed by streaming consumers. No throughput claims have been measured.
