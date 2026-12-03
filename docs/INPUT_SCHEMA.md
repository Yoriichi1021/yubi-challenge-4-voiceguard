# Proposed contract 1.0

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

Initial event vocabulary includes CALL_STARTED, IDENTITY_VERIFICATION_REQUESTED, IDENTITY_VERIFIED, IDENTITY_VERIFICATION_FAILED, CONSENT_GRANTED, CONSENT_REVOKED, SENSITIVE_INFORMATION_DISCLOSED, RESTRICTED_ACTION_REQUESTED, RESTRICTED_ACTION_EXECUTED, HUMAN_HANDOFF and CALL_ENDED. Later add reset, expiry and explicit coverage signals through versioned rules.

## Order, trust and replay

Sequence is authoritative within one call/session and shared across sequenced events and turns. Compare prerequisites strictly before the action. Physical array order is immaterial. Equal timestamps can have distinct sequence positions. Duplicate sequence positions for distinct records or backwards event time are integrity conflicts. Timestamp-only turns cannot establish order at ambiguous boundaries. Preserve uncertainty on gaps or unreliable coverage; never infer a successful prerequisite from silence.

Trust comes from the ingestion channel plus an allowlist binding producer to event type, subject and session. Proposed roles include telephony for lifecycle, identity provider for authentication, consent service for grants/revocations and action service for executed actions. A source string in an uploaded file is a claim; demo fixtures assume a documented producer binding. Natural-language assertions never establish successful authentication. Check temporal scope at action time. State is keyed by call/customer/session.

Within a call, identical event ID and normalized content represent one occurrence. Conflicting content under that ID produces integrity findings. Track call ID plus normalized revision digest and relevant schema/policy/engine/model versions for replay. Missing trustworthy evidence yields review unless independent reliable evidence confirms a violation. Unknown schemas and unparseable records produce explicit processing errors with a line locator.

## Machine-readable result

One JSONL result per input record, independent of UI. Include schema_version, source line reference, call_id when recoverable, revision/configuration identity when known, processing_status (OK/PARTIAL/ERROR), decision (PASS/REVIEW/VIOLATION or null for unprocessable input), severity (INFO/LOW/MEDIUM/HIGH/CRITICAL, null if inapplicable), findings and redacted diagnostic codes. PASS requires completed mandatory checks within scope. REVIEW reflects uncertainty. VIOLATION requires a confirmed configured breach. A partial audit can retain confirmed findings. ERROR cannot yield PASS.

Each confirmed finding records finding_id, call_id, policy_id/version, category, severity, detection_method, relevant event_id or turn_id/span or explicit missing-prerequisite reference, redacted evidence, explanation, optional confidence and review recommendation. Distinguish telemetry defects, customer attempts and agent violations. Persist safe evidence identifiers and sanitized excerpts only. Confidence cannot suppress a deterministic finding. These contracts remain design targets pending implementation and regression fixtures.
