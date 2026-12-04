# Assignment compliance matrix

Statuses apply to the evidence in the current workspace. Official requirements come from the candidate-supplied protocol.

| Requirement | Artifact | Verification method | Evidence | Status |
|---|---|---|---|---|
| Exact Problem 4 identity and purpose | README, MASTER_SPEC, SUBMISSION | Inspect title and quoted brief | Consistent selected problem and scope | COMPLETE |
| README architecture and run instructions | README, ARCHITECTURE | Execute deterministic and hybrid examples | Both CLI modes verified. Final integrated sample command pending | IN PROGRESS |
| One build/run command on representative sample in <3 minutes | Final README, sample and timing record | Time release command from documented starting state | Deterministic audit available; release workflow untimed | PENDING |
| Pinned dependency configuration | .python-version, pyproject.toml, uv.lock | Lock check, locked sync and imports | 3.11.9; 19 packages resolved | COMPLETE |
| Additional project commitment to Docker | Future Dockerfile | Build and run pinned sample | Client, Compose and daemon checked only | PENDING |
| Modular src/ codebase | src/voiceguard | Import and invoke installed module | Typed domain, validation, policies, stream, engine and CLI | COMPLETE |
| Automated unit, edge and invariant tests (correctness 35%) | tests/, policy catalog | Full branch-coverage suite | 179 passed, 92% combined coverage (171 core + 8 dashboard/reviewer). Persistent I6/I12, competing explicit revisions, rollback, crash/replay and read-only dashboard security/projections verified | COMPLETE for current engine + dashboard |
| Engineering rigor (25%) | Lock, tests, quality config and decisions | Rebuild, lint, format and review | Bounded integration, SQLite transaction, read-only dashboard verification and quality checks pass. Docker/release reproduction pending Phase 7 | IN PROGRESS |
| Novel inputs, adversarial and stress verification | Test fixtures, MODEL_CARD, BENCHMARKS | Independent fixture and scenario expectations, frozen evaluation, replay and fault injection | 25 deterministic cases, 102 held-out turns, 19 challenge calls, 100k structured-oracle matches and 900 mixed-run replays | COMPLETE within synthetic scope |
| 100k calls/day; performance and quantitative depth (20%) | BENCHMARKS, results/phase5 | Time full hybrid and deterministic paths, inspect durable results | 100,000 unique hybrid audits in 347.699 s, 287.61 calls/s; latency, peak resident memory, profile and projected 10× load recorded | COMPLETE within measured conditions |
| Technical defense (20%) | DECISIONS, ARCHITECTURE, final report | Trace claims to implementation and measurements | Initial rationale documented | IN PROGRESS |
| ≤800-word report, mandatory header and eight sections | SUBMISSION.md | Review final word count, headings and content | Draft with placeholders | IN PROGRESS |
| AI utility/model audit and genuine corrected flaw | AI_ASSISTANCE_LOG, SUBMISSION | Check provenance, actual failure and regression | Launcher, two core lifecycle defects, Phase 4/5 safeguards, and Phase 6 malformed-evidence 503 mapping diagnosed, corrected and regression tested; Phase 7–8 to track | IN PROGRESS |
| Candidate name, institution/roll, accessible repo URL and SHA | Header and coordinator handoff | Candidate and reviewer-access checks; git rev-parse | Metadata pending; tracked SHA representation needs clarification | PENDING |
| Freeze and protect submitted branch before operational deadline | Final repository and handoff | Compare coordinator SHA to Git; verify timing | No submitted branch | PENDING |
| Local foundation checkpoint (project milestone) | Local Git | Resolve identity and inspect staged changes | Foundation checkpoint 750671a verified | COMPLETE |
