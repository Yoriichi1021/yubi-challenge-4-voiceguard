# Assignment compliance matrix

Statuses apply to the evidence in the current workspace. Official requirements come from the candidate-supplied protocol.

| Requirement | Artifact | Verification method | Evidence | Status |
|---|---|---|---|---|
| Exact Problem 4 identity and purpose | README, MASTER_SPEC, SUBMISSION | Inspect title and quoted brief | Consistent selected problem and scope | COMPLETE |
| README architecture and run instructions | README, ARCHITECTURE | Execute deterministic and hybrid examples | Both CLI modes, verified model bootstrap, query, dashboard and sample executed | COMPLETE |
| One build/run command on representative sample in <3 minutes | Final README, sample and timing record | Time release command from documented starting state | Cold enhanced Docker build and reconciled sample 55.633 s, exit 0. [Timing](../results/phase7b/verification.json) | COMPLETE under measured conditions |
| Pinned dependency configuration | .python-version, pyproject.toml, uv.lock | Lock check, locked sync and imports | 3.11.9; 19 packages resolved | COMPLETE |
| Additional project commitment to Docker | Dockerfile and compose.yaml | Build and run pinned sample | Pinned Linux amd64 runtime, UID 10001, non-editable package, offline sample and internal HTTP probes verified | COMPLETE |
| Modular src/ codebase | src/voiceguard | Import and invoke installed module | Typed domain, validation, policies, stream, engine and CLI | COMPLETE |
| Automated unit, edge and invariant tests (correctness 35%) | tests/, policy catalog | Full branch-coverage suite | Phase 7B native suite passed 202 tests at 94% combined coverage. Independent clean Windows and Linux installations each passed 202 tests. Persistent I6/I12, competing explicit revisions, rollback, crash/replay and read-only dashboard security/projections verified | COMPLETE for current engine + dashboard |
| Engineering rigor (25%) | Lock, tests, quality config and decisions | Rebuild, lint, format and review | Bounded integration, SQLite transaction, read-only dashboard verification and quality checks pass. Cold release and clean installations passed | COMPLETE for release engineering |
| Novel inputs, adversarial and stress verification | Test fixtures, MODEL_CARD, BENCHMARKS | Independent fixture and scenario expectations, frozen evaluation, replay and fault injection | 25 deterministic cases, 102 held-out turns, 19 challenge calls, 100k structured-oracle matches and 900 mixed-run replays | COMPLETE within synthetic scope |
| 100k calls/day; performance and quantitative depth (20%) | BENCHMARKS, results/phase5 | Time full hybrid and deterministic paths, inspect durable results | 100,000 unique hybrid audits in 347.699 s, 287.61 calls/s; latency, peak resident memory, profile and projected 10× load recorded | COMPLETE within measured conditions |
| Technical defense (20%) | DECISIONS, ARCHITECTURE, final report | Trace claims to implementation and measurements | Report covers temporal and sparse algorithms, guarantees, measured bottlenecks and projected 10× load | PREPARED for candidate defense |
| ≤800-word report, mandatory header and eight sections | SUBMISSION.md | Review final word count, headings and content | Eight required headings, header intact, within 800 whitespace-delimited words including header and headings | PREPARED pending repository URL and target SHA |
| AI utility/model audit and genuine corrected flaw | AI_ASSISTANCE_LOG, SUBMISSION | Check provenance, actual failure and regression | Launcher, two core lifecycle defects, Phase 4/5 safeguards, and Phase 6 malformed-evidence 503 mapping documented. Phase 7 fixture isolation, experiment destinations and frozen release identity verified | COMPLETE through Phase 7B |
| Candidate name, institution/roll, accessible repo URL and SHA | Header and coordinator handoff | Candidate and reviewer-access checks; git rev-parse | Candidate name, roll and institution supplied. URL and tracked SHA representation pending | PENDING |
| Freeze and protect submitted branch before operational deadline | Final repository and handoff | Compare coordinator SHA to Git; verify timing | No submitted branch | PENDING |
| Local foundation checkpoint (project milestone) | Local Git | Resolve identity and inspect staged changes | Foundation checkpoint 750671a verified | COMPLETE |
