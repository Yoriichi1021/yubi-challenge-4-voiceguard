# Design decisions

| Decision | Rationale and boundary | State |
|---|---|---|
| Exact PSF CPython 3.11.9 on x64 Windows | Code Integrity rejected the newer uv-managed 3.11.18 DLL. The official Python NuGet distribution runs from ignored .tools with a valid PSF executable signature. Avoid machine registration or PATH edits. The older patch requires reevaluation when an approved newer build becomes available. | Implemented |
| uv 0.13.12, exact direct/build pins and uv.lock | Recreate the environment without global pip installs. WinGet manifest hash verified the portable uv archive. Keep venv, downloads and caches out of Git. | Implemented |
| Module CLI | Installed module runs via the verified interpreter, including from a different directory. Generated console launchers were blocked on this host. | Implemented |
| Policy JSON and typed state machine | Version traceable configurable rules; session-scoped event ordering permits deterministic replay. Trusted producer and subject binding matter more than transcript assertions. | Planned |
| Deterministic + probabilistic evidence | Keep structured findings independently reproducible. TF-IDF and linear classification fit CPU constraints and supply uncertainty for review; aggregation preserves confirmed severity. | Planned |
| SQLite and bounded call workers | Transactions and uniqueness support retries. A serialized writer limits contention; bounded submission limits memory. Measure writer and worker saturation before distribution. | Planned |
| Independent synthetic evaluation | Real data is unavailable. Separate templates/scenarios and held-out fixtures; report leakage checks and domain limitations. | Planned |
| Local inference and static dashboard | Offline operation supports reproducible review and keeps sensitive calls away from paid runtime services. Machine outputs remain usable without UI. | Planned |
