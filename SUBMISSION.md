Submission Header: Problem 4 – AI Voice Agent Safety & Invariant Verification

Candidate Name: Asish Mishra

Institution & Roll Identifier: Vellore Institute of Technology (VIT), Vellore | 23BKT0095

GitHub Repository Link: https://github.com/Yoriichi1021/yubi-challenge-4-voiceguard

Target Commit Hash: 68f3ea8d996aa983bd990334676824c24cbe184c (verified implementation revision). The exact frozen submission commit SHA is provided separately in the submission message, since embedding a commit's own SHA within a tracked document changes the resulting commit hash.

### 1. Problem Definition

An autonomous voice agent can expose account details, act without consent or misstate a balance. At 100,000 calls per day, reviewers need continuous, independent checks with traceable evidence. VoiceGuard audits speaker-attributed dialogue and recorded actions against nine financial-services demonstration policies. Its conclusions depend on the completeness, attribution and authenticity of upstream records.

### 2. Solution Approach with usecase

Run the Compose sample. It verifies the frozen model, generates calls, writes a durable ledger and reconciles the results. To investigate identity disclosure, open the separate local Lab and audit a verified account. Move verification after disclosure and inspect P01. Edit only the conversation to request a bypass. The supplied event history stays intact. The operational screen flags an unresolved request for review, while trusted telemetry can independently establish an executed violation. This division preserves event guarantees when wording is ambiguous.

### 3. User Interface Design wherever applicable

The Lab runs the actual Python evaluator on editable dialogue and simulated events. Findings link to unambiguous input positions. Editing clears the prior result. The read-only historical dashboard distinguishes calls, versioned audits and ingestion attempts. Reviewers filter by policy or severity, inspect withheld evidence and consult Engineering evidence for measured results. The CLI streams JSONL and exports full attempt histories.

### 4. System Architecture & Technical Approach

Python 3.11.9 provides CPU inference and transactional SQLite without a remote service. Sorting n observations costs O(n log n). A per-session state machine indexes authentication, scoped grants and authoritative facts. Decimal arithmetic compares amounts within the configured tolerance. Sparse word/character TF-IDF features and five logistic classifiers score speaker and previous-turn context. Validation families select thresholds. Short or unfamiliar text can abstain. Confirmed findings take precedence over uncertainty.

### 5. Invariants, Concurrency & Edge Conditions

Later authentication cannot authorize earlier disclosure. Revoked consent cannot authorize a transfer. Conflicting turn identities are quarantined. One writer commits the audit, findings and attempt before acknowledgement. SHA-256 binds normalized input and behavioral versions, so retries retain attempt history without duplicating a canonical assessment. In-flight work and within-call batches are bounded. Tests cover incorrect order, disputed identities, refusal attribution, malformed input, racing writers, rollback, crash replay and failed inference.

### 6. Empirical Benchmarks & Performance Metrics

The historical Windows 11 i7-1360P run used one worker, synthetic calls and durable SQLite. It processed 100,000 distinct calls in 347.699 s (287.61/s), with 122.6 MiB peak working set and 2.61/5.60/23.23 ms p50/p95/p99 receipt-to-commit latency. All structured-policy expectations matched, with zero processing or persistence failures. Within-call batching gave a measured 2.30× speedup.

The frozen model scored 0.902 validation macro F1 and 0.735/0.797 held-out macro/micro F1 on 102 synthetic turns. Historical challenge decisions matched 12/19. On 1,000 identical calls the previous/corrected implementations took 3.750/3.723 s with identical decisions. Both versions stored 1,000 audits with zero foreign-key errors. The corrected release passed 226 tests on Windows and Linux, with 94% combined Windows coverage. The cold implementation export built and reconciled 100 calls in 79.623 s.

### 7. Trade-Off Analysis & Scalability Limits

The historical rate was 248.49× the daily average. Sparse evaluation and serialized writes dominated. At that rate one million calls would take about 58 minutes and yield 528,920 referrals at this synthetic mix. This projection excludes field bursts and human review time. Measure queue depth and latency before partitioning by stable call identity. Preserve replay guarantees per partition and calibrate reviewer priorities on independently labeled field data. Indirect or non-English bypass wording can escape detection.

### 8. AI Assistance Audit Log (Mandatory)

ChatGPT assisted planning and reviewed the candidate’s P07 observation. Codex CLI (candidate-reported gpt-6.2-astra) supported implementation, testing and release verification. Google Antigravity (candidate-reported Hydrogen 4 High) contributed reviewer hardening, tests and usability work. Asish directed the project, reviewed decisions and personally found the bypass miss. A clean export exposed assistant-generated dashboard tests that depended on a developer model. A temporary fitted fixture restored genuine hybrid coverage on both platforms. [AI assistance audit](docs/AI_ASSISTANCE_LOG.md)
