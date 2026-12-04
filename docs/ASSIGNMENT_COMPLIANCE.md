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
| Automated unit, edge and invariant tests (correctness 35%) | tests/, policy catalog | Full branch-coverage suite | 167 passed, 91% combined coverage. Persistent I6/I12, independent writer races, rollback and crash/replay verified | IN PROGRESS |
| Engineering rigor (25%) | Lock, tests, quality config and decisions | Rebuild, lint, format and review | Bounded integration, SQLite transaction and quality checks pass. Release reproduction pending | IN PROGRESS |
| Novel inputs, adversarial and stress verification | Test fixtures, MODEL_CARD, results/phase3 | Independent labels, grouped split and challenge review | 25 deterministic cases verified. Frozen model scored on 102 held-out turns and 19 challenge calls. Stress workloads pending | IN PROGRESS |
| 100k calls/day; performance and quantitative depth (20%) | Phase 3 measurements and future system benchmarks | Time model and full pipeline separately | Six fresh-process 200-record measurements in results/phase4. Full daily workload pending | IN PROGRESS |
| Technical defense (20%) | DECISIONS, ARCHITECTURE, final report | Trace claims to implementation and measurements | Initial rationale documented | IN PROGRESS |
| ≤800-word report, mandatory header and eight sections | SUBMISSION.md | Review final word count, headings and content | Draft with placeholders | IN PROGRESS |
| AI utility/model audit and genuine corrected flaw | AI_ASSISTANCE_LOG, SUBMISSION | Check provenance, actual failure and regression | Launcher and two core lifecycle defects diagnosed, corrected and regression tested; future use to track | IN PROGRESS |
| Candidate name, institution/roll, accessible repo URL and SHA | Header and coordinator handoff | Candidate and reviewer-access checks; git rev-parse | Metadata pending; tracked SHA representation needs clarification | PENDING |
| Freeze and protect submitted branch before operational deadline | Final repository and handoff | Compare coordinator SHA to Git; verify timing | No submitted branch | PENDING |
| Local foundation checkpoint (project milestone) | Local Git | Resolve identity and inspect staged changes | Foundation checkpoint 750671a verified | COMPLETE |
