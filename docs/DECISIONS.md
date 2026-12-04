# Design decisions

| Decision | Rationale and boundary | State |
|---|---|---|
| Exact PSF CPython 3.11.9 on x64 Windows | Code Integrity rejected the newer uv-managed 3.11.18 DLL. The official Python NuGet distribution runs from ignored .tools with a valid PSF executable signature. Avoid machine registration or PATH edits. The older patch requires reevaluation when an approved newer build becomes available. | Implemented |
| uv 0.13.12, exact direct/build pins and uv.lock | Recreate the environment without global pip installs. WinGet manifest hash verified the portable uv archive. Keep venv, downloads and caches out of Git. | Implemented |
| Module CLI | Installed module runs via the verified interpreter, including from a different directory. Generated console launchers were blocked on this host. | Implemented |
| Policy JSON and typed state machine | Version traceable configurable rules; session-scoped event ordering permits deterministic replay. Trusted producer and subject binding matter more than transcript assertions. | Implemented within demo trust boundary |
| Deterministic + probabilistic evidence | Independent logistic scores add review findings under the same configured policy IDs. Existing deterministic evidence and maximum confirmed severity survive aggregation. Family-held-out evaluation documents failures. | Implemented and tested |
| SQLite and bounded call workers | Transactions and uniqueness support retries. A serialized writer limits contention; bounded submission limits memory. Measure writer and worker saturation before distribution. | Planned |
| Independent synthetic evaluation | Real data is unavailable. Separate templates/scenarios and held-out fixtures; report leakage checks and domain limitations. | Planned |
| Local inference and static dashboard | Offline operation supports reproducible review and keeps sensitive calls away from paid runtime services. Machine outputs remain usable without UI. | Planned |

Phase 2 uses a closed schema to reject misspelled safety fields and interprets outcome-specific event names as authoritative assertions only after producer/association checks. A gap or conflict ends reliable prerequisite-history reasoning for the remainder of a call. This can increase REVIEW volume but avoids granting or accusing on incomplete history. A separately verified end boundary survives subsequent uncertainty.

Use full SHA-256 references and fixed evidence descriptions so reports can be joined to the source revision without copying raw sensitive text. Hashes are linkable and can be guessed for small ID spaces; storage/access controls remain future integration concerns. Financial data uses decimal strings with a bounded precision and an explicit tolerance. Keep the package version 0.1.0 for foundation compatibility and version the deterministic engine separately.
