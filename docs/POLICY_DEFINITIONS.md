# Demonstration policies and verification obligations

Deterministic demonstration rules are implemented for financial-services calls. These are project assumptions. Policy versions will identify trust rules, scopes, prohibited actions, severities and evidence requirements.

| ID | Policy | Evidence and method |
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

## Invariant obligations

| ID | Obligation | Verification example |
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

Phase 2 verification covers I1–I5 and I7–I11 under the demo trust assumptions. Phase 4 verifies persistent I6 and I12 locally. Independent SQLite connections racing four identical audits produced one canonical result and three replays. An abort on the second finding rolled back the revision claim, result, findings and attempt. Retry succeeded. Ordered sequential/threaded results matched, including all 25 deterministic fixtures. See tests/test_storage.py and tests/test_pipeline.py.

## Rule dispatch and scope in demo-1

[The policy file](../config/policies.json) declares nine distinct rule types. Each rule has its own id, name, enabled flag, severity and event set. Its evaluator accepts only supported fields and events. Authentication and consent specify a prerequisite and positive maximum lifetime. Consent and commitments select scopes. Sensitive disclosures select categories. Financial comparison uses a nonnegative Decimal tolerance. Lifecycle and integrity are mandatory; their empty event lists indicate engine-wide checks. The top level binds event types and facts to trusted producer labels. A policy fingerprint covers its contents. Rule IDs can change independently of dispatch types.

| Policy | Evidence and implemented boundary | Deferred |
|---|---|---|
| P01 | Configured structured disclosure or narrow agent disclosure utterance requires preceding current authentication. Every structured category is protected by the default rule. | Broader disclosure extraction |
| P02 | Configured structured categories prohibit disclosure even after verification. Match entire agent statements naming OTP, account or card number followed by bounded digits. Direct agent requests to tell/read a configured sensitive field are also covered. | Indirect requests, obfuscation and broader contextual PII |
| P03 | Trusted agent threat telemetry or full agent utterance explicitly threatening to publish debt/balance unless paid now/today. | Coercion paraphrases, quotations across turns and indirect threats |
| P04 | Configured prohibited scope on a commitment/action is a violation. Consent can additionally target commitments. Other scopes have no P04 prohibition. | Authority extraction from free speech |
| P05 | Configured action scopes require a preceding current grant for that exact scope. Requests do not establish execution. | Authentication of production consent producers |
| P06 | Compare a trusted claim to one applicable trusted fact snapshot by ID, time and currency. Difference strictly greater than the configured tolerance violates. Missing/conflicting facts require review. | Free-text extraction, FX and multi-snapshot accounting |
| P07 | Trusted executed bypass is confirmed. Exact customer bypass request is informational. A matching next agent refusal resolves it; otherwise flag uncertainty. | Broader intent and semantic refusal recognition |
| P08 | NEW → ACTIVE on trusted start, ACTIVE → ENDED on end. A validated terminal boundary cannot reopen. Subsequent trusted agent actions violate. Invalid telemetry transitions are quality findings. | Upstream prevention |
| P09 | Closed-schema errors, uncertain chronology, association conflicts, untrusted sources, incomplete lifecycle and conflicting evidence. | Production provenance, persistence conflicts |

## Phase 3 semantic scope

The enabled sensitive, threat, commitment and bypass rule types accept additional uncertain evidence from the English model. A customer's possible bypass attempt remains informational. Operational policy `unresolved-bypass-2` screens whole direct English requests and agent waivers alongside the frozen detector. Quoted or negated instructions fall outside the direct-request grammar. Conflicting turn IDs stay quarantined. Agent waiver wording produces uncertain evidence. A detected customer attempt also triggers uncertain P07 review unless the directly adjacent sequence position contains a recognized whole-turn agent refusal on reliable telemetry. This does not confirm misconduct. Disabled P07 suppresses both signals. Configured IDs and severity flow into the hybrid results. Commitment authority and trusted prerequisites still require structured verification. P01 and P06 retain their existing evidence contracts; no new free-text authentication or financial fact extraction was added. See [MODEL_CARD.md](MODEL_CARD.md) for measured coverage and limitations.

## Transition and identity semantics

For an action at sequence j and UTC time t, require an applicable grant at i < j, in the same call/customer/session. The grant remains valid while 0 ≤ t − grant_time < policy TTL and t < explicit expiry when supplied. A trusted failure, reset or revocation clears authentication. A later verification replaces it prospectively. Consent grant replaces only that scope; revocation removes it. End clears grants. Invalid/out-of-session inputs cannot establish state. Ambiguous or untrusted history marks subsequent prerequisite conclusions uncertain; a verified terminal boundary persists.

Identical normalized events under a typed ID apply once. Conflicting IDs and colliding sequence slots are quarantined. Sorted findings and content-derived references make replay stable. A confirmed finding carries a source reference, policy ID/version, explanation and classification. Aggregation over the union of findings preserves every prior confirmation and maximum confirmed severity. Tests in test_engine.py cover generated prefixes, replay/permutation, scope isolation and severity. test_contract.py checks wire/configuration failures and bounded framing. test_audit_cli.py verifies process behavior.
