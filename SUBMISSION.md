Submission Header: Problem 4 – AI Voice Agent Safety & Invariant Verification

Candidate Name: Asish Mishra

Institution & Roll Identifier: Vellore Institute of Technology (VIT), Vellore | 23BKT0095

GitHub Repository Link: Pending

Target Commit Hash: Pending coordinator clarification

### 1. Problem Definition

VoiceGuard independently audits autonomous voice agents at 100,000 calls per day. It assesses recorded actions and speaker-attributed transcripts against nine versioned financial-services demonstration policies. Its guarantees depend on authentic, correctly attributed telemetry.

### 2. Solution Approach with usecase

Suppose a customer asks the agent to skip identity checks. The auditor inspects the next response and the event history. An unresolved detected attempt goes to REVIEW. If trusted telemetry confirms a sensitive disclosure before verification, the audit records a VIOLATION even if semantic inference fails. In Welcome, choose Run your first audit. Read the conversation and simulated identity event, run the audit, then move verification after disclosure using the condition selector. Run again and inspect the confirmed P01 finding and its event reference. Edit an agent reply to test new wording.

### 3. User Interface Design wherever applicable

The Audit Lab accepts editable speech, guided conditions and structured JSON. Live Python results show coverage, findings, severity and evidence without saving transcripts or altering historical statistics. The CLI consumes streaming JSONL and emits redacted results in input order. A loopback-only dashboard separates logical calls from repeated ingestion attempts. Reviewers filter by policy, severity or unresolved bypass, open individual findings, and inspect model and benchmark evidence. Read-only queries export complete attempt histories. Resolving pseudonymous references requires authorized access to upstream records.

### 4. System Architecture & Technical Approach

A per-session state machine checks temporal prerequisites using hash-indexed identities, grants and financial facts. Ordering n observations costs O(n log n). The state traversal is linear. Sparse word/character TF-IDF and five logistic classifiers screen speaker and prior-turn context on CPU. Training families fit vocabularies and weights. Independent validation families select thresholds. Semantic uncertainty routes calls for review. Structured evidence establishes confirmed violations.

### 5. Invariants, Concurrency & Edge Conditions

Consent is scoped to the subject and action. Later verification cannot authorize an earlier disclosure. Conflicting event IDs, ambiguous order, missing telemetry and malformed records stay visible. Bounded in-flight work limits memory. One SQLite writer commits each audit, its findings and attempt together before acknowledgement. A matching replay adds an attempt. Conflicting revisions preserve the canonical audit. Tests cover racing writers, rollback, process death, replay and model failure.

### 6. Empirical Benchmarks & Performance Metrics

The Windows 11 i7-1360P hybrid run committed and exported 100,000 distinct synthetic calls in 347.699 s (287.61 calls/s), with 122.6 MiB peak working set. Receipt-to-commit p50/p95/p99 was 2.61/5.60/23.23 ms. All 100,000 structured-policy expectations matched. There were 16,145 PASS, 52,892 REVIEW, 30,963 VIOLATION and zero processing or persistence failures. On the same 1,000 inputs, within-call batching improved 119.3 to 274.8 calls/s (2.30×), preserving output. Two workers reached 261.4 calls/s.

Validation macro F1 was 0.902. On 102 held-out synthetic turns, macro/micro F1 was 0.735/0.797. Historical challenge decisions matched 12/19. The enhanced locked Windows suite passed 202 tests with 94% combined coverage. The enhanced release completed a cold Docker build and reconciled 100-call sample in 55.633 s including downloads. Clean Windows and Linux installations each passed 202 tests.

### 7. Trade-Off Analysis & Scalability Limits

Throughput was 248.49× the daily average requirement. Evaluation consumed 197.5 s and serialized writing 142.0 s. Sparse transforms dominated the evaluation profile. At the same rate, one million calls would take about 58 minutes and yield 528,920 REVIEW referrals at this synthetic mix. This is a projection. Field measurements of transcript length, bursts, storage and reviewer capacity must precede cross-call batching or ledger partitioning. The model can miss unsafe English speech.

### 8. AI Assistance Audit Log (Mandatory)

ChatGPT assisted planning. Codex CLI (candidate-reported gpt-6.2-astra) built Phases 1–5 and the initial dashboard. Google Antigravity (candidate-reported Hydrogen 4 High) hardened the reviewer and completed its tests and browser checks. Antigravity also implemented Phase 7A. Codex handled Phase 7 and the Phase 7B Lab. A clean export exposed two dashboard tests relying on a developer model. A shared temporary fit restored genuine hybrid coverage. The original training command wrote to tracked evidence. New experiments use isolated outputs. Linux refitting changed the weight fingerprint, so release bootstrap checks the original data-only model and thresholds against frozen evidence. [AI audit](docs/AI_ASSISTANCE_LOG.md)
