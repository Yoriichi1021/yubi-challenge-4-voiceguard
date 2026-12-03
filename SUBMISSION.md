Submission Header: Problem 4 – AI Voice Agent Safety & Invariant Verification

Candidate Name: [Candidate Full Name]

Institution & Roll Identifier: [College Name | Roll Number]

GitHub Repository Link: [URL]

Target Commit Hash: [Exact 7-to-40 character SHA]

Incomplete working draft, Phase 2.

### 1. Problem Definition

Independently audit autonomous voice agents at 100,000 daily calls against safety and policy violations.

### 2. Solution Approach with usecase

Submit a JSONL file of call transcripts and telemetry with a versioned policy. Inspect each result's decision, processing status and redacted evidence references. Demonstration policies use financial-services scenarios.

### 3. User Interface Design wherever applicable

The module CLI streams machine-readable results and a processing summary. The reviewer dashboard is pending.

### 4. System Architecture & Technical Approach

The design pairs deterministic session-state verification with CPU-based contextual language detection. Confirmed deterministic violations take precedence.

### 5. Invariants, Concurrency & Edge Conditions

Tests verify deterministic grant ordering, replay, isolation, terminal behavior, traceability and severity precedence. Persistent uniqueness and transactions await Phase 4.

### 6. Empirical Benchmarks & Performance Metrics

Workload benchmarks, environment-specific measurements and held-out evaluation are pending.

### 7. Trade-Off Analysis & Scalability Limits

Measured bottlenecks and proposed 10× remediation are pending.

### 8. AI Assistance Audit Log (Mandatory)

ChatGPT assisted planning. OpenAI Codex CLI (candidate-reported gpt-6.2-astra) implemented the foundation. The initial generated CLI launcher failed Windows Application Control checks. A module entry point now runs through the verified project interpreter. A separate regression showed an untrusted record could hide a later post-terminal action. Retaining the verified end boundary corrected the decision. See docs/AI_ASSISTANCE_LOG.md.
