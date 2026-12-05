# Assignment compliance and release review

| Mandatory requirement | Implementation and verification | Boundary |
|---|---|---|
| One-command execution | The README Compose command built the clean implementation export and exited 0 after a 100-call offline hybrid audit. Cold 79.623 s, warm 6.782 s, including persistence and reconciliation. | First build requires registry and package access. Host and cache conditions are recorded. |
| Strict dependency pinning | Digest-pinned CPython and uv images, exact CPython 3.11.9 and uv 0.13.12, pinned runtime and development dependencies. The 19-package lock passed verification. Separate clean Windows and Linux installs ran the suite. | Verified on Windows x64 and Linux amd64. |
| Empirical invariant verification | 226 tests passed on both platforms. Pytest/Hypothesis exercise ordering, session isolation, decimal comparisons, confirmation precedence, crash/replay, partial inference and SQLite rollback. | Guarantees depend on declared policies and the supplied evidence. |
| Dynamic and adversarial generalization | 25 historical adversarial fixtures, family-separated ML evaluation, 24 new P07 cases and paired 1,000-call comparison. A prior 100,000-call synthetic run matched every structured oracle. | Historical challenge decisions matched 12/19. No production accuracy estimate. |
| Codebase freeze | The selected implementation and subsequent report/evidence commit are distinguished in SUBMISSION.md and handover. Verify branch and tag against the coordinator SHA before publishing. | Reviewer access, external branch protection and submission remain with the candidate. The tracked SHA convention has no coordinator confirmation. |

## Independent review

| Surface | What was inspected or exercised |
|---|---|
| Ingestion and canonicalization | Bounded line reads/draining, JSON and schema checks, normalized UTC/Decimal values, content-based identity and exact retransmissions. |
| Policy and state | Versioned allowlists and enable flags, session attribution, authentication expiry, grant/revoke, restricted actions, fact applicability, sequence conflicts, lifecycle closure and confirmed-first severity. |
| Language and replay | Exact deterministic evidence, frozen model dimensions and fingerprints, threshold abstention, operational waiver grammar and role/adjacency checks. All 1,000 hybrid IDs changed with the version, all deterministic IDs stayed stable. |
| Persistence and concurrency | Bounded ordered scheduling, per-call contexts, serialized prediction/writing, WAL/FULL transactions, conflict handling, query/export and fault tests. |
| CLI, reviewer and Lab | Installed-module startup, model bootstrap, actual export/read-only reconciliation, keyset navigation, pseudonymous references, ephemeral input and plain-English abstention. |
| Local HTTP and packaging | Loopback socket, exact Host/Origin, JSON and byte limits, single admission lock, controlled failure responses, no permissive CORS, fixed assets, DOM text construction and CSP. Linux sample ran network-disabled as UID 10001. |

The candidate found a P07 false negative. Whole-turn operational screening now records plausible customer attempts and uncertain agent waivers. Review of the first correction identified duplicate finding IDs on conflicting versions of a turn. Disputed IDs are now quarantined and the full pipeline stores the resulting quality finding. Independent state rules and frozen ML artifacts retain their original behavior. Longer paraphrases, disputed telemetry and real-world producer authentication remain outside the verified claims.

The required README, eight-section report, Dockerfile, lock, modular source and tests ship in the archive. Historical measurements retain their producing versions. The defense guide covers measured bottlenecks and the projected 10× workload. [Final checks](../results/final/release.json) · [Model card](MODEL_CARD.md) · [P07 comparison](../results/phase7c/comparison.json) · [Publication checklist](HANDOVER.md)
