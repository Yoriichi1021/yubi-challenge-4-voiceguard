# Design decisions

## Phase 7 release boundary

The first Linux image built successfully, but a fresh liblinear fit changed the parameter fingerprint. The largest absolute coefficient and intercept differences from Windows were 3.22e-13 and 4.24e-12. All three vocabulary and IDF arrays, training hash and bands matched. Ship only the original selected gzip JSON in `data/release`. Bootstrap validates the frozen IDs, stages and verifies the deployment, and publishes the directory in one rename. Keep new fits and evaluations in `output/experiment`. Test bootstrap twice, mismatched evidence, preserved deployment, and actual released inference on Linux and Windows.

The Phase 6 rich-ledger fixture opened the working directory's selected model. Two dashboard assertions failed in a model-free export. Share the existing temporary semantic fit across tests and point the hybrid fixture at its files. Preserve the production pipeline and every ledger assertion. Move fresh experiment reports from tracked Phase 3 evidence to ignored output. Compare the selected detector's parameter and settings IDs with the original evidence during sample reconciliation. Reuse the Phase 5 seed, pipeline and independent per-line reconciliation for the small evaluator run.

## Phase 7A frontend usability choice

On `phase7-ui-enhancement` (from `7060a2e`), the static reviewer adds a welcome-first landing view (`#welcome`), a plain-English P01–P09 policy catalog (`#policies`), a descriptive policy `<select>` filter, an About & Help view (`#help`), conservative ledger-provenance labeling, and plain-language decision/severity/redaction explanations aligned with `engine.aggregate()`. Explorer pagination (`First`/`Previous`/`Next`) tracks visited cursors in an in-memory map per filter set rather than introducing SQL `OFFSET` queries or fabricating total page counts, preserving the bounded 25-row keyset backend API unchanged. Backend Interactive Audit Lab execution and `/api/evidence` phase alignment remain deferred to Phase 7B.

## Reviewer architecture

Phase 6 implements separate read-only projections in `reviewer.py` and a localhost-only HTTP server in `dashboard.py` serving static HTML/CSS/JS (`src/voiceguard/web/`) without external frameworks or runtime dependencies. The existing export reconstructs complete findings for every attempt, which is appropriate for JSONL export but unnecessarily expensive for a table page. The dashboard uses the same read-only storage opener (`readonly=True`), keyset `(run_id, source_line)` pagination (page size 25), and offset-paged findings, plus explicit `EvidenceError` / UTF-8 / type validation so corrupt stored records or evidence artifacts fail cleanly with HTTP 503. No ledger migration is needed.

| Decision | Rationale and boundary | State |
|---|---|---|
| Exact PSF CPython 3.11.9 on x64 Windows | Code Integrity rejected the newer uv-managed 3.11.18 DLL. The official Python NuGet distribution runs from ignored .tools with a valid PSF executable signature. Avoid machine registration or PATH edits. The older patch requires reevaluation when an approved newer build becomes available. | Implemented |
| uv 0.13.12, exact direct/build pins and uv.lock | Recreate the environment without global pip installs. WinGet manifest hash verified the portable uv archive. Keep venv, downloads and caches out of Git. | Implemented |
| Module CLI | Installed module runs via the verified interpreter, including from a different directory. Generated console launchers were blocked on this host. | Implemented |
| Policy JSON and typed state machine | Version traceable configurable rules; session-scoped event ordering permits deterministic replay. Trusted producer and subject binding matter more than transcript assertions. | Implemented within demo trust boundary |
| Deterministic + probabilistic evidence | Independent logistic scores add review findings under the same configured policy IDs. Existing deterministic evidence and maximum confirmed severity survive aggregation. Family-held-out evaluation documents failures. | Implemented and tested |
| SQLite and bounded call workers | Transactions and uniqueness support retries. A serialized writer limits contention; bounded submission limits memory. Measured single-worker throughput exceeded two and four workers on the Phase 4 sample. | Implemented and tested |
| Independent synthetic evaluation | Real data is unavailable. Separate templates/scenarios and held-out fixtures; report leakage checks and domain limitations. | Planned |
| Local inference and static dashboard | Offline operation supports reproducible review and keeps sensitive calls away from paid runtime services. Machine outputs remain usable without UI. | Implemented and tested |

Phase 2 uses a closed schema to reject misspelled safety fields and interprets outcome-specific event names as authoritative assertions only after producer/association checks. A gap or conflict ends reliable prerequisite-history reasoning for the remainder of a call. This can increase REVIEW volume but avoids granting or accusing on incomplete history. A separately verified end boundary survives subsequent uncertainty.

Use full SHA-256 references and fixed evidence descriptions so reports can be joined to the source revision without copying raw sensitive text. Hashes are linkable and can be guessed for small ID spaces; storage/access controls remain future integration concerns. Financial data uses decimal strings with a bounded precision and an explicit tolerance. Keep the package version 0.1.0 for foundation compatibility and version the deterministic engine separately.

## Phase 4 design before implementation

Retain the Phase 2 identity for unlabeled inputs. Add an optional revision label to the parser and hash it into a labeled revision. Bind each call/label to its first normalized revision in SQLite. Exercise changed labels, conflicting payloads and unchanged legacy hashes. Separate durable attempts from canonical results so transient failures cannot claim a completed identity. Exercise independent writers, rollback and contradictory replay. Use ordered bounded futures and one writer per pipeline. Compare sequential and threaded execution on identical inputs. Serialize access to the loaded semantic detector; vectorizer internals need no concurrent access. The Phase 3 challenge miss motivates an operational hybrid review rule for detected attempts lacking an adjacent explicit refusal. Version it separately and keep historical evaluation reproducible. Test speaker, adjacency, confirmed findings and disabled rules.

## Phase 5 execution choice

Select the existing inline worker with up to 64 windows from one call per prediction. A 1,000-call paired comparison produced identical hybrid output hashes, 2.30× throughput over single-turn inference and lower durable tail latency than two workers. Per-call FULL transactions retain the verified recovery boundary. A cross-call model batcher or a second writer would add failure and ordering cases. The measured daily workload and profile give the baseline for revisiting those costs. [Evidence](BENCHMARKS.md)

## Phase 7B · isolated local audit execution

The historical ledger omits raw inputs by design. To let reviewers change a fictional call and see its real assessment, add one bounded, same-origin POST to the loopback reviewer. Reuse the CLI per-record assessor and operational hybrid evaluator, with the original data-only release model loaded once and checked against the frozen training record. Keep SQLite out of this path. Compare entire result envelopes, exercise input and concurrency limits, hash the preserved artifacts and verify the installed release.

## Operational P07 review revision · 5 December 2026

The verified-before-disclosure Lab fixture missed a direct request to bypass verification in the locked 7B runtime. Extend the versioned operational review in hybrid.py with a bounded English grammar for direct requests and agent waivers. Keep evidence attributed to the originating speaker, require a reliable adjacent response for resolution, and preserve confirmed-first aggregation. Regression cases cover unseen wording, quoted speech, negation, refusals, independent event violations, abstention and changed audit identity. The frozen model, historical evaluation mode and deterministic rules retain their existing versions.
