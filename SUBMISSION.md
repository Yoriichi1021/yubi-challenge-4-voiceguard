Submission Header: Problem 4 – AI Voice Agent Safety & Invariant Verification

Candidate Name: [Candidate Full Name]

Institution & Roll Identifier: [College Name | Roll Number]

GitHub Repository Link: [URL]

Target Commit Hash: [Exact 7-to-40 character SHA]

Incomplete working draft, Phase 4.

### 1. Problem Definition

Independently audit autonomous voice agents at 100,000 daily calls against safety and policy violations.

### 2. Solution Approach with usecase

Submit a JSONL file of call transcripts and telemetry with a versioned policy. Inspect each result's decision, processing status and redacted evidence references. Demonstration policies use financial-services scenarios.

### 3. User Interface Design wherever applicable

The module CLI streams machine-readable results and a processing summary. SQLite query/export supports reviewer filtering. The dashboard is pending.

### 4. System Architecture & Technical Approach

The auditor pairs deterministic session-state verification with role-aware sparse word and character TF-IDF and five binary logistic classifiers. Model concerns enter review. Trusted deterministic evidence establishes violations.

### 5. Invariants, Concurrency & Edge Conditions

Tests verify deterministic grant ordering, replay, isolation, terminal behavior, traceability and severity precedence. SQLite enforces per-audit uniqueness and atomically commits findings and ingestion history. Tests cover four racing writers, rollback and crash replay.

### 6. Empirical Benchmarks & Performance Metrics

On 102 family-held-out synthetic turns, macro F1 was 0.735 and micro F1 was 0.797. On 19 separately authored challenge calls, 12 decisions matched expectations. One unsafe agent bypass received PASS. The CPU model screened 10,775 turns/s in warm batches of 64 on an i7-1360P with one native thread. On 200 short records including 20 replays, fresh sequential CLI processes with durable SQLite and JSONL reached 666 deterministic and 139 hybrid records/s. The daily-volume benchmark remains pending.

### 7. Trade-Off Analysis & Scalability Limits

Measured bottlenecks and proposed 10× remediation are pending.

### 8. AI Assistance Audit Log (Mandatory)

ChatGPT assisted planning. OpenAI Codex CLI (candidate-reported gpt-6.2-astra) implemented the foundation. The initial generated CLI launcher failed Windows Application Control checks. A module entry point now runs through the verified project interpreter. A separate regression showed an untrusted record could hide a later post-terminal action. Retaining the verified end boundary corrected the decision. See docs/AI_ASSISTANCE_LOG.md.
