# Phase 2 verified · 3 December 2026

The deterministic auditor is implemented and tested. Phase 3 requires separate authorization. Repository root is C:\Users\Asish\Desktop\Yubi_Challenge. The existing Phase 1 commit is 750671a28c3d65fd47c3c0e38dced4f026a15023. Git identity is configured; no remotes were present. Retrieve the Phase 2 checkpoint with `git log -1 --format=%H --grep="implement deterministic safety"`.

## Environment

Windows 11 x64 on Intel Core i7-1360P with 16 logical processors and about 16 GB RAM (Phase 1 inventory). Phase 2 rechecked project-local uv 0.13.12, project CPython 3.11.9, global Python 3.14.7, Docker daemon 29.10.1 and Compose v5.8.1. The five original tests passed before edits. Existing .venv, .tools, pyproject.toml and uv.lock were reused. No installation, global configuration or dependency changes.

## Verification evidence

Commands below use `$uv = '.\.tools\bin\uv.exe'` in PowerShell.

| Verification | Result |
|---|---|
| & $uv lock --check | Passed, 19 packages |
| & $uv run --locked python --version | Python 3.11.9 |
| & $uv run --locked python -m voiceguard --help / --version | Audit subcommand listed; package 0.1.0 |
| & $uv run --locked python -m pytest -q | 123 passed, 0 failed, including all five baseline cases |
| & $uv run --locked python -m pytest --cov=voiceguard --cov-branch --cov-report=term-missing | 123 passed. Combined statement/branch coverage 93%; engine and validation 98%, policy/domain/stream 100%. CLI subprocesses are exercised without subprocess coverage collection; exceptional nesting and some rule/lifecycle branches remain uncovered. |
| & $uv run --locked ruff check . and & $uv run --locked ruff format --check . | Both passed |
| audit --input data/examples/call-v1.jsonl --policy config/policies.json | 1 deterministic PASS |
| audit --input data/examples/adversarial-v1.jsonl --policy config/policies.json | 25 lines: 4 PASS, 6 REVIEW, 14 VIOLATION, 1 ERROR. Tests compare each line to independently authored expectations. |

The 123 cases include 45 contract/ingestion tests, 71 deterministic engine cases, two subprocess integration tests and five original smoke tests. Five Hypothesis properties exercise prefix authorization, permutation/replay, unrelated consent, severity and malformed-line isolation. See the [AI audit](AI_ASSISTANCE_LOG.md) for two verified lifecycle regressions. These functional measurements establish neither classification accuracy nor throughput.

## Remaining

No Phase 2 implementation blocker. Planned work includes Phase 3 semantic detection and held-out evaluation, Phase 4 persistent idempotency and concurrency, workload measurements, dashboard, Docker release validation and coordinator handoff. Final SHA representation in the tracked report still needs coordinator clarification.

## Historical Phase 1 inspection

| Item | Observation |
|---|---|
| OS / CPU | Windows 11 Home Single Language 10.0.26200 x64; Intel Core i7-1360P, 16 logical processors; Intel Iris Xe graphics reported |
| Memory / disk | Windows reported 15.65 GiB visible RAM, 8.28 GiB available at inspection; C: had about 776.2 GiB free |
| Global Python | python and py -0p initially identified CPython 3.14.7; WindowsApps alias also on PATH. python --version remained 3.14.7 after setup. Launcher present. python -m pip reported 26.2.1; standalone pip.exe was blocked by Application Control. |
| Tool setup | WinGet 1.29.380 present. uv initially absent from PATH. Retrieved portable uv 0.13.12 from the Astral release and checked WinGet's SHA-256. Local executable .tools/bin/uv.exe. |
| Project Python | PSF Python NuGet 3.11.9 x64 extracted into .tools/cpython. Authenticode reported Valid for the PSF python.exe. .venv/Scripts/python.exe is the active locked project interpreter. |
| Installation side effects | uv installed a user-managed 3.11.18 runtime under the user's uv Python directory with --no-bin. Windows blocked its DLL and it is unused. uv populated its user cache. The working runtime, tools and venv are project-local. No global package installs, PATH changes, security changes, admin operations or restarts. |
| Docker | Client and responding daemon 29.10.1, desktop-linux context, Docker Compose v5.8.1. Container build and sample execution pending Phase 7. |

The initial workspace contained only .git. The candidate subsequently configured Git identity and created the foundation checkpoint before Phase 2.
