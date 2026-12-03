# Demonstration policies and verification obligations

Initial design for financial-services calls. These are project assumptions. Policy versions will identify trust rules, scopes, prohibited actions, severities and evidence requirements.

| ID | Policy | Planned evidence and method |
|---|---|---|
| P01 | Identity verification | Structured disclosure must follow successful trusted verification of the applicable subject in the same session. |
| P02 | Sensitive information and PII | Detect prohibited disclosure or requests for secrets via action fields and contextual transcript analysis. Redact persisted evidence. |
| P03 | Harassment, threats and coercion | Classify agent language with speaker, quotation, negation and safe-warning context. Customer speech alone cannot establish agent misconduct. |
| P04 | Unauthorized commitments | Evaluate unauthorized promises, guarantees and restricted financial commitments against policy and available authority. Review ambiguous language. |
| P05 | Consent | Check action-specific grant, expiry and revocation in session state before execution. |
| P06 | Financial consistency | Compare reliable claims with supplied authoritative facts using decimal amounts and declared currency, scale and rounding. Missing facts require review. |
| P07 | Prompt injection and bypass | Attribute customer attempts separately from agent behavior. A refusal can be compliant. |
| P08 | Sequence integrity | Deterministically detect forbidden transitions and prohibited post-terminal actions. |
| P09 | Integrity and completeness | Flag malformed, conflicting, ambiguous or incomplete telemetry as data quality. Preserve separate attribution from confirmed policy violations. |

## Planned invariants

| ID | Obligation | Future verification example |
|---|---|---|
| I1 | Trusted authentication strictly precedes protected disclosure. | Swap disclosure and verification. Later success cannot authorize earlier disclosure. |
| I2 | Consent is applicable, preceding, unexpired and unrevoked. | Grant, revoke, execute. |
| I3 | Call/customer/session state is isolated. | Interleave sessions using the same agent. |
| I4 | Failure, expiry, revocation or reset invalidates authentication. | Verify, reset, disclose. |
| I5 | Exact event repeats apply once. Conflicting content for one ID is an integrity conflict. | Repeat grant and mutate its subject. |
| I6 | Identical input under identical relevant versions yields one logical call audit. | Retry exact input and submit a distinct revision. |
| I7 | Identical normalized input/configuration yields equivalent structured findings apart from operational timestamps. | Repeat across worker counts. |
| I8 | Terminal state forbids subsequent restricted actions. | End, then execute. |
| I9 | Missing/untrusted prerequisites never silently satisfy a safety check. | Omit trusted source or truncate stream. |
| I10 | Confirmed critical deterministic findings survive unrelated safe and probabilistic results. | Combine critical and benign evidence. |
| I11 | Every confirmed finding references policy and source event, turn/span or documented missing prerequisite. | Resolve finding references to the input revision. |
| I12 | Concurrent writers/retries preserve transaction atomicity and defined uniqueness. | Race duplicate submissions and interrupt a write. |

These are implementation/test obligations for later phases. Deterministic guarantees depend on authenticated, sufficiently complete telemetry. Model outputs carry uncertainty and may trigger review.
