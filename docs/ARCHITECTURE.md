# Planned audit architecture

Only the package and information CLI exist in Phase 1.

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
