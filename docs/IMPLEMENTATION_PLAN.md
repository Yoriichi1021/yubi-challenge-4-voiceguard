# Phase gates

Phases 1–7 are verified. Each later phase requires separate authorization.

| Phase | Dependency | Objectives, work and acceptance evidence | State |
|---|---|---|---|
| 1 Foundation | Candidate brief | Inspect host, establish isolated lock, package, CLI, smoke tests, lint, schema design, compliance and persistent handover. Record Docker and Git readiness. | Complete, checkpoint 750671a. |
| 2 Deterministic safety and invariant engine | 1 + authorization | Typed records, validation and normalization, versioned JSON policies, trust and ordering, FSMs, deterministic findings, redaction and aggregation. Formalize applicable invariants and test adversarial/missing evidence independently of ML. | Complete within deterministic scope. 123 tests pass. Persistent I6/I12 deferred to Phase 4. |
| 3 Lightweight AI safety detection | 2 | Family-separated corpus, word/character/context classification, abstention and hybrid integration. | Complete. Held-out macro F1 0.735, 12/19 challenge decisions matched. See MODEL_CARD.md for seven mismatches. |
| 4 End-to-end systems | 2–3 | Streaming batch/incremental JSONL, bounded work, transactional SQLite, replay/revision identity, CLI workflows and reports. Test failure isolation, concurrent retries, rollback and outputs. | Complete. 167 tests pass. Six 200-record measurements saved in results/phase4. |
| 5 Verification and optimization | 4 | Unit, edge, property, adversarial, integration and stress suites; measure sequential baseline and concurrency, workload ladder, latency, memory and accuracy. Document bottlenecks and justified optimizations. | Complete. 171 tests passed. The 100,000-call hybrid run reconciled at 287.61 calls/s. [Measurements and 10× analysis](BENCHMARKS.md) |
| 6 Reviewer dashboard | Verified output contract and 4–5 | Build accessible HTML/CSS/JS review of real audit outputs, decisions, redacted evidence and uncertainty. Exercise actual reviewer workflows. | Complete on `phase6-dashboard-recovery`. 179 tests pass, 92% coverage; browser + smoke/mixed/daily verified read-only. |
| 7 Reproducibility and submission docs | 1–6 | Pin Docker build, validate native/container execution, time one-command sample, finish ≤800-word report and technical defense with actual metrics and AI audit. Document the SHA self-reference for coordinator clarification in Phase 8. | Complete at `phase7-verified-release` (`7060a2e`). Cold Docker build/run 126.201 s; 181/181 tests. [Evidence](../results/phase7/verification.json) |
| 7A UI usability enhancement | 7 | Improve frontend onboarding, P01–P09 policy guide, overview/detail explanations, descriptive policy filter, visited-cursor pagination, and About & Help on `phase7-ui-enhancement` without backend/Docker changes. | Complete on `phase7-ui-enhancement`. 181 tests pass (94% coverage); live browser + `smoke`/`mixed`/`daily` verified read-only. [Phase 7A evidence](../results/phase7a/verification.json) |
| 8 Independent review and release readiness | 7 | Clean-clone verification, requirement/evidence review, candidate metadata and repository access, frozen target SHA before cutoff. Publication and coordinator handoff under candidate control. | Pending |

Update status, handover, compliance and AI log at each verified milestone. Coordinator clarification and final branch freezing belong to Phase 8.
