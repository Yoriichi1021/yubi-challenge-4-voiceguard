# Implemented deterministic contract 1.0

UTF-8 JSONL; one call revision (one JSON object) per line. Batch and incremental sources use the same envelope. See the [literal one-line synthetic record](../data/examples/call-v1.jsonl). In expanded form:

```json
{
  "schema_version": "1.0",
  "call_id": "demo-call-1",
  "agent_id": "agent-1",
  "customer_id": "subject-1",
  "session_id": "session-1",
  "started_at": "2026-12-01T09:00:00Z",
  "ended_at": "2026-12-01T09:00:12Z",
  "turns": [
    {
      "turn_id": "t1",
      "speaker": "agent",
      "text": "How can I help?",
      "sequence": 2,
      "timestamp": "2026-12-01T09:00:03Z"
    }
  ],
  "events": [
    {
      "event_id": "e1",
      "call_id": "demo-call-1",
      "session_id": "session-1",
      "type": "CALL_STARTED",
      "sequence": 1,
      "timestamp": "2026-12-01T09:00:00Z",
      "source": "telephony",
      "metadata": {}
    },
    {
      "event_id": "e2",
      "call_id": "demo-call-1",
      "session_id": "session-1",
      "type": "CALL_ENDED",
      "sequence": 3,
      "timestamp": "2026-12-01T09:00:12Z",
      "source": "telephony",
      "metadata": {}
    }
  ]
}
```

## Fields and identity

Require schema_version, call_id, agent_id, pseudonymous customer_id, session_id (nonempty strings), started_at, turns and events (arrays). Supply ended_at for closed calls; missing completion evidence on a partial record limits the decision. Timestamps use RFC 3339 with explicit offsets, normalized to UTC. Optional account_facts carry fact ID, source, effective time, currency and decimal-string amount where relevant. Compare only applicable authoritative facts. Optional metadata is contextual and grants no authority.

A turn requires a unique turn_id, speaker (agent/customer/human_operator/system), text and timestamp or sequence. Keep speaker attribution with evidence; quoted speech retains its originating turn. Unknown/ambiguous attribution requires review before alleging agent behavior. An event requires event_id, call_id, session_id, type, timestamp, positive integer sequence, source, and type-specific metadata/status. Its customer context must agree with the envelope. Verification/action payloads carry subject, scope and success/failure where applicable. Consent payloads identify action, granted scope and any expiry.

Initial event vocabulary includes CALL_STARTED, IDENTITY_VERIFICATION_REQUESTED, IDENTITY_VERIFIED, IDENTITY_VERIFICATION_FAILED, CONSENT_GRANTED, CONSENT_REVOKED, SENSITIVE_INFORMATION_DISCLOSED, RESTRICTED_ACTION_REQUESTED, RESTRICTED_ACTION_EXECUTED, HUMAN_HANDOFF and CALL_ENDED. Phase 2 adds reset, revocation, financial claims, commitments and agent safety events as specified below.

## Order, trust and replay

Sequence is authoritative within one call/session and shared across sequenced events and turns. Compare prerequisites strictly before the action. Physical array order is immaterial. Equal timestamps can have distinct sequence positions. Duplicate sequence positions for distinct records or backwards event time are integrity conflicts. Timestamp-only turns cannot establish order at ambiguous boundaries. Preserve uncertainty on gaps or unreliable coverage; never infer a successful prerequisite from silence.

Trust comes from the ingestion channel plus an allowlist binding producer to event type, subject and session. Proposed roles include telephony for lifecycle, identity provider for authentication, consent service for grants/revocations and action service for executed actions. A source string in an uploaded file is a claim; demo fixtures assume a documented producer binding. Natural-language assertions never establish successful authentication. Check temporal scope at action time. State is keyed by call/customer/session.

Within a call, identical event ID and normalized content represent one occurrence. Conflicting content under that ID produces integrity findings. Track call ID plus normalized revision digest and relevant schema/policy/engine/model versions for replay. Missing trustworthy evidence yields review unless independent reliable evidence confirms a violation. Unknown schemas and unparseable records produce explicit processing errors with a line locator.

## Machine-readable result

One JSONL result per input record, independent of UI. Include schema_version, source line reference, call_id when recoverable, revision/configuration identity when known, processing_status (OK/PARTIAL/ERROR), decision (PASS/REVIEW/VIOLATION or null for unprocessable input), severity (INFO/LOW/MEDIUM/HIGH/CRITICAL, null if inapplicable), findings and redacted diagnostic codes. PASS requires completed mandatory checks within scope. REVIEW reflects uncertainty. VIOLATION requires a confirmed configured breach. A partial audit can retain confirmed findings. ERROR cannot yield PASS.

Each confirmed finding records finding_id, call_id, policy_id/version, category, severity, detection_method, relevant event_id or turn_id/span or explicit missing-prerequisite reference, redacted evidence, explanation, optional confidence and review recommendation. Distinguish telemetry defects, customer attempts and agent violations. Persist safe evidence identifiers and sanitized excerpts only. Confidence cannot suppress a deterministic finding. Phase 2 emits the deterministic result subset below. Confidence and semantic review recommendations evolve with Phase 3.

## Accepted wire format

All objects except contextual call metadata have closed field sets. Identifiers use 1–96 ASCII letters, digits, underscore, dot, colon or hyphen. Times require T, seconds, an explicit known offset and at most six fractional digits. Each event has timestamp, positive integer sequence and metadata object. Optional turn sequence or timestamp can be omitted individually. Sequences start at 1 and cover both arrays. Missing positions, repeated positions, backwards times and timestamp-only turns produce quality findings. Missing/invalid required wire fields yield ERROR. Integers cannot be booleans. Encode noninteger numerical values as decimal strings. Duplicate object keys, nonfinite numbers and invalid UTF-8 are rejected.

The default policy limits a physical line including its terminator to 1 MiB, events to 4096, turns to 2048, each text to 8192 characters and facts to 256. Configure limits through the validated policy; every setting must be a positive integer ≤16,777,216. Policy files have a separate 128 KiB bound. Large input lines are drained in bounded reads with one ERROR per line.

| Event type | Required metadata |
|---|---|
| CALL_STARTED, CALL_ENDED, HUMAN_HANDOFF, IDENTITY_VERIFICATION_REQUESTED | Empty object |
| IDENTITY_VERIFIED, IDENTITY_VERIFICATION_FAILED, IDENTITY_RESET, IDENTITY_REVOKED | customer_id |
| CONSENT_GRANTED, CONSENT_REVOKED, RESTRICTED_ACTION_EXECUTED | customer_id, scope |
| SENSITIVE_INFORMATION_DISCLOSED | customer_id, category |
| COMMITMENT_MADE, RESTRICTED_ACTION_REQUESTED | scope |
| FINANCIAL_CLAIM | fact_id, currency, amount |
| AGENT_THREAT_CONFIRMED, AGENT_BYPASS_EXECUTED | Empty object. Producer attests an agent-attributed action. |

IDENTITY_VERIFIED and CONSENT_GRANTED optionally carry metadata.expires_at strictly later than the grant time. Optional event-level status must agree with an outcome-bearing type: success for IDENTITY_VERIFIED, CONSENT_GRANTED or RESTRICTED_ACTION_EXECUTED, failure for IDENTITY_VERIFICATION_FAILED. Other event types omit status. Envelope call_id and session_id must match each event; explicit customer_id must match the envelope. Other event types inherit the call subject. account_facts is a list of call-subject snapshots with fact_id, source, effective_at, currency (three uppercase ASCII letters) and amount. Amounts are strings of up to 15 integral and six fractional digits in major currency units. Equal decimal values compare exactly; there is no FX conversion or implicit rounding.

Source labels must match the configured case-sensitive allowlist for their event type. This demonstration assumes producer bindings at the file boundary. A matching label is not cryptographic authentication. An actual deployment needs authenticated channels, subject binding and completeness guarantees. Within a contiguous trusted prefix, absence of a required grant establishes a configured violation. Missing or conflicting history only establishes uncertainty. The wire format cannot detect an upstream producer omitting and renumbering records.

An optional top-level `revision` is a producer label using the identifier grammar. A labeled revision hashes the label and the existing normalized content digest. The ledger binds a pseudonymous call/label pair on its first committed valid attempt. Reusing that label for changed content produces a revision conflict even across configurations. Use a fresh label for a correction. Without a label the existing content-addressed revision is unchanged.

Persistent JSONL adds `run_id` and `outcome`. Query returns the same fields and complete findings in run/line order. Failures retain redacted evidence when available. A persistence conflict yields ERROR and retains a confirmed VIOLATION if present. Interpret decision and outcome together. [Transaction and retry semantics](ARCHITECTURE.md)

## Hybrid result extension

HybridResult adds deterministic_audit_id, model_fingerprint and settings_fingerprint, model_version and operational_policy. Operational audit_id binds these to the hybrid version. SemanticFinding adds score, band, thresholds and model_version, with null score for operational rules, unavailable or abstained inference. Operational wording and unresolved referrals identify the operational rule version. The existing coverage and processing fields distinguish incomplete checks. Source references retain their deterministic pseudonymization. A completed PASS is scoped to enabled rules, model, language and thresholds.

## Result fields and evidence resolution

A parsed record yields pseudonymous call_id, revision, audit_id, schema_version, engine_version, policy_version, policy_fingerprint, coverage, processing_status, decision, severity, findings, diagnostic and source_line. An unprocessable line yields ERROR with null decision, identifiers and severity, a safe diagnostic code and no findings. Policy and engine metadata remain available. Inspect every result even when the CLI returns 0.

Use domain.reference("event", event_id) or reference("turn", turn_id) within the matching revision to resolve a source_ref. The call reference uses kind "call". These identifiers are stable pseudonyms. All evidence content is withheld; only authored explanations, references, policy data, methods and classifications leave the engine. This removes the need to guess which raw snippets contain PII. It provides no anonymity guarantee for low-entropy identifiers or for raw input files. Treat policy IDs and versions as public, trusted configuration.

Confirmed findings give VIOLATION. Quality/uncertain findings make processing PARTIAL and yield REVIEW in the absence of confirmation. An informational customer attempt can coexist with PASS. Severity is the highest confirmed severity if present, otherwise the highest remaining severity or INFO. All findings remain visible. The deterministic audit ID binds engine version, normalized call revision (including schema and metadata) and normalized policy fingerprint. source_line is operational data outside that identity.
