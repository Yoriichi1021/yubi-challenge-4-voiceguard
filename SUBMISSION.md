Submission Header: Problem 4 – AI Voice Agent Safety & Invariant Verification

Candidate Name: [Candidate Full Name]

Institution & Roll Identifier: [College Name | Roll Number]

GitHub Repository Link: [URL]

Target Commit Hash: [Exact 7-to-40 character SHA]

Working draft after Phase 6. Candidate and release fields are pending.

### 1. Problem Definition

Independently audit autonomous voice agents at 100,000 daily calls against safety and policy violations.

### 2. Solution Approach with usecase

Submit a JSONL file of call transcripts and telemetry with a versioned policy. Inspect each result's decision, processing status and redacted evidence references. Demonstration policies use financial-services scenarios.

### 3. User Interface Design wherever applicable

The module CLI streams machine-readable results and a processing summary, and SQLite query/export supports filtered JSONL extraction. A localhost-only read-only web reviewer (`python -m voiceguard dashboard`) projects SQLite schema 1 into four static HTML/CSS/JS views: Overview (calls, canonical audits vs. ingestion attempts, decision/severity/policy charts, recent runs), Audit explorer (reference-prefix search, decision/severity/policy/run/unresolved-bypass filters, keyset pagination), Audit detail (redacted findings and verification fingerprints), and Engineering evidence (measured benchmarks, model metrics, and workload limits).

### 4. System Architecture & Technical Approach

The auditor pairs deterministic session-state verification with role-aware sparse word and character TF-IDF and five binary logistic classifiers. Model concerns enter review. Trusted deterministic evidence establishes violations.

### 5. Invariants, Concurrency & Edge Conditions

Tests verify deterministic grant ordering, replay, isolation, terminal behavior, traceability and severity precedence. SQLite enforces per-audit uniqueness and atomically commits findings and ingestion history. Tests cover four racing writers, rollback and crash replay.

### 6. Empirical Benchmarks & Performance Metrics

On 102 family-held-out synthetic turns, frozen macro F1 was 0.735 and micro F1 was 0.797. The historical hybrid matched 12/19 challenge decisions. One missed bypass motivated a separately versioned safeguard that refers unresolved detected attempts for review.

On Windows 11, i7-1360P and CPython 3.11.9, the full hybrid pipeline committed 100,000 distinct synthetic calls and flushed their JSONL in 347.699 s (287.61 calls/s). Framed-record-to-commit latency was 2.61/5.60/23.23 ms at p50/p95/p99. Peak working set was 122.6 MiB with one call in flight. All 100,000 exports and expected confirmed policy sets matched. SQLite stored 16,145 PASS, 52,892 REVIEW and 30,963 VIOLATION with zero processing or persistence errors. On 1,000 identical inputs, sequential per-turn inference reached 119.3 calls/s. Within-call batching reached 274.8 with identical output. Two workers reached 261.4. The locked suite passed all 179 tests at 92% combined coverage.

### 7. Trade-Off Analysis & Scalability Limits

Measured throughput was 248.5× the required daily average. The daily run spent 197.5 s evaluating and 142.0 s writing. TF-IDF transforms dominated profiled evaluation. One million calls would take about 58 minutes at the same rate. That workload remains a projection. At this synthetic mix, 10× volume would yield 528,920 REVIEW referrals. Production needs measured referral rates, prioritized human review and bounded ingestion for bursts. Longer transcripts or slower storage could justify cross-call inference batching or partitioned ledgers after replay and recovery tests.

### 8. AI Assistance Audit Log (Mandatory)

ChatGPT assisted planning. OpenAI Codex CLI (candidate-reported gpt-6.2-astra) implemented Phases 1–5 and the initial Phase 6 dashboard. Google Antigravity (Hydrogen 4 High) completed Phase 6 verification, error-handling hardening, human-review limit projections, and dashboard tests. The initial generated CLI launcher failed Windows Application Control checks; a module entry point now runs through the verified project interpreter. A lifecycle regression showed an untrusted record could hide a later post-terminal action; retaining the verified end boundary corrected it. Phase 6 recovery also caught unhandled non-dict JSON/UTF-8 evidence failures and added strict 503 mapping. See docs/AI_ASSISTANCE_LOG.md.
