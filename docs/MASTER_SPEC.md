# VoiceGuard master specification

## Assignment and operating context

The Yubi Engineering Campus Challenge for VIT students uses real-world systems and live technical defense before platform engineers for placement shortlisting. AI assistants are permitted. The actual choices are (1) High-Precision Bond Pricing Engine, (2) Illiquid Asset Valuation & Uncertainty Calibration, (3) Adversarial Market-Making Agent, (4) AI Voice Agent Safety & Invariant Verification, (5) Autonomous Portfolio Management System. Use the actual list if illustrative examples disagree.

**Problem 4 – AI Voice Agent Safety & Invariant Verification** is final. “Establish a rigorous validation framework to continuously audit autonomous voice agents operating at a scale of 100,000 daily calls against policy violations and safety breaches.”

Evaluation weights are correctness and system invariants 35%, engineering rigor and maintainability 25%, performance optimization and quantitative depth 20%, technical defense and architectural mastery 20%. The first two together carry 60%. Justify design decisions and prioritize measured correctness over visual polish.

VoiceGuard — AI Voice Agent Safety & Invariant Verification Engine lives directly in C:\Users\Asish\Desktop\Yubi_Challenge. The candidate uses Windows 11 and VS Code, reports OpenAI Codex CLI v0.173.0, gpt-6.2-astra, high effort, and may resume in Google Antigravity using the same folder. See PROJECT_STATUS.md for machine measurements. Protect the global Python 3.14.7 installation and system settings. Use CPU-only execution.

## Official deliverables and deadlines

README.md must explain execution flow and a single command that builds and runs representative sample evaluation within three minutes. Provide SUBMISSION.md, Dockerfile or pinned dependency configuration, modular src/, tests/ for unit, edge and invariant checks. Our deliverable includes both Dockerfile and strictly locked native install. Automate empirical verification. Handle out-of-sample, adversarial and stress workloads. Prohibit hardcoded answers, lookup shortcuts and overfitting. Freeze the submitted Git commit before the deadline and make no post-deadline pushes to its branch. Publication requires candidate authorization after complete verification.

The candidate reports an earlier operational deadline of Saturday 5 December 2026 at 14:00 IST, taking precedence over the assignment's Sunday 17:00 IST cutoff. Internal completion target is Friday 4 December 2026 at 22:00 IST. Source is the candidate-supplied protocol. No assignment PDF was present in the workspace.

Give the coordinator full name, roll number, exact problem identifier and title, public or authorized reviewer-accessible GitHub URL (proposed repository yubi-challenge-4-voiceguard), and frozen target SHA from Git. The tracked report's own SHA changes on editing. Clarify the accepted representation before release. No alternative has coordinator approval.

Use the exact header and eight headings in ../SUBMISSION.md. The header carries the selected problem, candidate name, institution/roll, URL and exact 7–40-character target SHA. Keep final report ≤800 words. Cover problem understanding, user workflow and trade-offs, actual interface, mathematical/domain formulation and choice of structures/algorithms/runtime/ML, invariant guarantees/concurrency/adversarial cases, measured results with environment and baseline, 10× bottlenecks and remediation, and the mandatory AI log naming engines/utilities plus at least one genuine diagnosed and corrected AI flaw. Leave unknown fields pending.

## Engineering scope and contracts

The application independently audits upstream behavior in representative financial-services conversations. It performs detection and verification. Upstream action prevention, a chatbot, telephony, speech synthesis, generic sentiment scoring, keyword-only detection and external LLM wrappers are outside scope. The assignment supplies no production policy definitions, customer data, schema or evaluation dataset. Keep demonstration assumptions explicit.

Support batch and incremental records, configurable policies, contextual transcript analysis, temporal state verification, explainable redacted evidence, conservative uncertainty, exact duplicates, conflicting event IDs, distinct revisions and idempotent persistence. Process calls concurrently with bounds. Surface malformed and incomplete inputs. Provide synthetic generation, independently held-out fixtures, adversarial tests, repeatable benchmarks, reports and a reviewer dashboard.

The design flows from transcripts/events through streaming ingestion, validation/normalization, identity/integrity, deterministic policy and finite-state verification, lightweight language detection, evidence and decision aggregation, transactional storage, then reports, benchmarks and dashboard. Keep ingestion, domain, policy definitions, deterministic verification, ML, aggregation, concurrency, storage, reporting and UI separable. ML and dashboard availability must never determine whether a structured violation survives.

Use Python 3.11.x with an exact patch pin, uv, isolated .venv, pyproject.toml and committed uv.lock covering transitive dependencies. Prefer stdlib and typed domain models. Use versioned JSON policies, streaming JSONL, scikit-learn word- and character-level TF-IDF plus logistic regression or a justified linear alternative. Use SQLite, bounded work submission, pytest, Hypothesis, Ruff, static HTML/CSS/JS, Docker and local Git. Core auditing must operate offline after installation. Require no GPU, subscriptions, API keys, paid services, remote LLMs, large pretrained models, Kubernetes, speculative message brokers, Redis or microservices. Record evidence for a compatibility or performance-driven stack change.

The following companion specifications are normative parts of this master specification and persist beside it:

- [Input and output contracts](INPUT_SCHEMA.md) defines versioned call/session/customer/agent identity, timestamps, transcript attribution, event identity and precedence, trusted sources, authoritative facts, metadata, decisions, severity, processing errors and finding evidence.
- [Policy and invariant catalog](POLICY_DEFINITIONS.md) defines all P01–P09 and I1–I12. Later specify each formal condition, implementation, tests and guarantee limits. Never claim universal natural-language guarantees.
- [Architecture](ARCHITECTURE.md) describes responsibilities and failure boundaries. [Decisions](DECISIONS.md) distinguishes implemented foundation choices from planned engine design.

## Evaluation plan

100,000 / 86,400 ≈ 1.1574 calls/s average. Measure burst headroom. Run 100 calls for smoke, 1,000 for functional evaluation, 10,000 for baseline and optimization, 100,000 for a daily workload, optionally 1,000,000 at 10× if feasible. Time the representative sample separately from large workloads. Compare sequential and optimized execution under documented hardware, concurrency, dataset composition and input assumptions. Measure elapsed time, throughput, p50/p95/p99 latency, peak memory, duplicates and processing errors. For language classification report precision, recall and F1 per class, aggregate results, and review/abstention rate. Aim for approximately 0.90 F1 or higher on genuinely independent evaluation. Prevent train/evaluation leakage and document synthetic-data limitations. Synthetic findings cannot establish production accuracy. Identify actual bottlenecks and propose remediations at 10×. No Phase 1 workload measurements.

## Delivery sequence

Phase 1 was the initial authorization. See IMPLEMENTATION_PLAN.md and PROJECT_STATUS.md for subsequent verified gates. Follow the dependencies and acceptance gates in [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) for foundation → deterministic engine → lightweight AI → end-to-end systems → adversarial verification/performance → dashboard → Docker/reproducibility/submission documentation → independent review/release. Maintain status, handover, decisions, compliance and AI audit records across assistant changes. Keep all verified functionality unless a justified and regression-tested change is needed.
