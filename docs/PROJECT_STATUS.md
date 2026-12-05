# Release verification in progress

The P07 correction passed 226 tests with 94% combined coverage. On the same 1,000 inputs the corrected and baseline decisions and logical findings agree. Next gate: time the clean implementation export, verify independent Windows/Linux installs and browser, then finalize report and freeze. See [evidence](../results/phase7c/verification.json).

# Phase 7B · 5 December 2026

The interactive Lab executes real operational hybrid audits against editable, fictional inputs without ledger writes. The native suite passed 202 tests at 94% combined coverage. Clean Windows and Linux installations also passed all 202 tests. The final application cleared the 180-second requirement in 55.633 s with an empty builder cache. The latest-suite display identifies its verification artifact. [Release checks](../results/phase7b/verification.json) · [Handover](HANDOVER.md)

# Phase 7A usability enhancement · 4 December 2026

Resumed on branch `phase7-ui-enhancement` from `phase7-verified-release` (`7060a2e`). Improved only static frontend assets (`src/voiceguard/web/index.html`, `dashboard.css`, `dashboard.js`) and documentation while preserving all protected Python modules, tests, policies, frozen model artifacts, dependency lock, and Docker configuration.

Added Welcome / Getting Started (`#welcome`), Safety Policies (`#policies`, P01–P09 with safe/unsafe examples and configured-vs-finding severity distinction), grouped sidebar navigation, About & Help (`#help`), conservative ledger provenance banner, descriptive policy `<select>` filter, Review/Unresolved-bypass explanations, plain-language Audit Detail decision/severity/redaction explanations grounded in `engine.aggregate`, and visited-cursor `First`/`Previous`/`Next` pagination without changing the 25-row keyset backend API.

Verified all 181 tests passing (`11.03 s`, `94%` combined branch/statement coverage), Ruff lint/format (`49` files), `uv lock --check` (`19` packages), and `git diff --check`. Verified `smoke` (`8080`, desktop `1280x800` & mobile `390x844`), `mixed` (`8081`), and `daily` (`8082`) in the live browser and via HTTP probes with zero console errors, zero CSP violations, zero failed requests, and identical pre/post SHA-256 checksums on all three Phase 5 ledgers. Docker timing (`126.201 s` cold) remains historical from `7060a2e` and requires re-verification after Phase 7B. [Phase 7A evidence](../results/phase7a/verification.json) · [Handover](HANDOVER.md)

# Phase 7 verification · 4 December 2026

On clean recovery branch `299ccd5`, the unchanged 179 tests passed at 92% combined coverage. Four tests used the rich hybrid ledger. Without a deployed model, the overview and HTTP tests failed (4 logical calls instead of 5). All eight dashboard tests now use their original assertions. The four hybrid fixtures load a genuine temporary fit.

The Linux training-based prototype correctly failed frozen parameter verification. The released bootstrap checks the original selected artifact, while experiment reports and refits go to ignored output. The independent 181-test suites passed on clean Windows and Linux, and the populated Windows suite reached 94% combined coverage. The clean Docker build and 100-call reconciled sample finished in 126.201 s with network acquisition. Phase 3–6 evidence, policy, lock, protected backend and local deployment/ledgers were preserved. [Release evidence](../results/phase7/verification.json) · [Phase 8 handoff](HANDOVER.md)

# Phase 6 verification · 4 December 2026

Resumed on branch `phase6-dashboard-recovery` from Codex's interrupted checkpoint `8c83819` (base Phase 5 verified commit `aaa5feb`). Completed Phase 6 recovery, hardening, automated tests, browser/HTTP verification, and documentation.

The final locked suite passed all 179 tests (171 existing + 8 new dashboard/reviewer tests) in 11.21 s with zero failures and 92% combined statement/branch coverage (`reviewer.py` 96%, `dashboard.py` 92%, `engine.py` 98%, `validation.py` 98%, `storage.py` 97%, `pipeline.py` 91%, `hybrid.py` 93%, `semantic.py` 96%, `policy.py`/`domain.py`/`stream.py` 100%). Ruff lint, formatting (45 files), `uv lock --check` (19 packages), and `git diff --check` passed. Protected Phase 1–5 backend modules, tests, policies, model artifacts, and `results/phase3`–`phase5` remain untouched.

Verified the localhost reviewer against `smoke` (`100` calls/audits/attempts) in a live local browser across desktop (`1280x800`) and mobile (`390x844`) viewports with zero console errors, zero CSP violations, and zero failed HTTP requests. Verified `mixed` (`100` calls/audits, `1,020` attempts: `100` stored, `900` duplicate, `20` invalid) and `daily` (`100,000` calls/audits/attempts, `237,616` findings, `6,895` critical confirmed) via read-only CLI launches and HTTP checks (`/api/overview`, `/api/audits` keyset pagination, `/api/detail`, `/api/evidence`), confirming all three Phase 5 SQLite ledgers remained byte-for-byte unchanged. Phase 7 (Docker packaging, timed sample command, and final submission) awaits authorization. [Handover](HANDOVER.md)

# Phase 5 verification · 4 December 2026

Resumed clean master at ea5f248. The unchanged locked baseline passed all 167 tests in 6.84 s. The 100,000-distinct-call hybrid run completed in 347.699 s at 287.61 calls/s with 237,616 findings and zero processing or persistence errors. All per-line oracle and export checks passed. The seeded benchmark, profile, 1,020-attempt mixed run, exact configurations and 10× projection are in [BENCHMARKS.md](BENCHMARKS.md). The frozen deployment and historical ML evidence retain their original fingerprints.

The final locked suite passed all 171 tests in 10.63 s with zero failures and 91% combined statement/branch coverage. Storage reached 97%, pipeline 91%, hybrid 93%, engine and validation 98%. Four new tests cover competing revision claims, bounded replay around oversized/malformed input, failure in the second semantic batch, and reproducible seeded output on separate ledgers. The original 25 deterministic adversarial cases, Phase 2 lifecycle regressions, Phase 4 topic-change safeguard and I6/I12 passed. Ruff lint, format (42 files) and the 19-package lock passed. No new production defect was observed. Phase 6 awaits authorization. [Handover](HANDOVER.md)

# Phase 4 verification · 4 December 2026

Started from clean master a4d8591ec7c386996ec841e622d2df9c98f701c7. All 146 baseline tests passed in 4.39 s before changes. The final locked branch-coverage suite passed all 167 tests in 6.87 s, including 5 storage, 8 pipeline and 8 additional hybrid regression cases. Coverage was 91% overall, 95% storage, 91% pipeline, 93% hybrid, 96% semantic, 98% deterministic engine and validation, and 100% stream, policy and domain. Ruff lint and format passed. CPython 3.11.9, uv 0.13.12, the 19-package lock and frozen Phase 3 evidence were preserved. The 25 adversarial fixtures still yielded 4 PASS, 6 REVIEW, 14 VIOLATION and one input error.

Five demonstration runs committed 29 attempts, 26 canonical results and 33 findings. Two attempts were replays and one was malformed. SQLite integrity_check returned ok and foreign_key_check returned no rows. The filtered P02 violation export contained one record. Tests exercised independent writers, a mid-finding rollback, abrupt process exit, lock timeout, worker and model failures, output failure after commit, retries and bounded ordered output. Local I6/I12 are verified within the documented SQLite assumptions.

The fixed systems comparison used 180 distinct synthetic calls plus 20 replays, fresh CLI processes and databases, WAL/FULL and flushed JSONL. Each run finished with zero processing errors. One/two/four workers yielded respectively 666.1/651.4/633.8 records/s deterministic and 139.2/135.2/134.9 hybrid, including interpreter startup. Each mode produced identical output hashes across worker counts. Default to one worker. Serialized persistence consumed 0.130 s of the 0.182 s sequential deterministic pipeline. Sequential hybrid evaluation consumed 0.313 s plus 0.163 s in the writer and substantial model/runtime setup. One small sample per configuration cannot establish sustained capacity, peak memory or tail latency at scale. [Full counters](../results/phase4/systems.json)

Verification used the README locked commands for Python version, pytest with branch coverage, Ruff lint/format and lock --check. The fixed comparison command was `.\.tools\bin\uv.exe run --locked python results/phase4/measure.py`. See HANDOVER.md for the operational API and remaining gates.

# Phase 3 verification · 4 December 2026

The frozen combined model, threshold fingerprints and synthetic corpus match the original training evidence. Evaluation is complete. Validation macro F1 was 0.902 and held-out macro F1 was 0.735. The separate challenge matched 12/19 expected call decisions. One agent bypass example incorrectly received a completed PASS. Keep these results with the current model.

Phase 3 verified on the existing locked environment. All 146 tests passed, including the original 123 and 23 semantic cases. Combined branch/statement coverage was 87% overall, 98% for the deterministic engine and validation, 100% for policy/domain/stream, 96% for semantic inference and 88% for hybrid integration. CLI subprocesses and the separately executed evaluation command are outside most suite coverage. Ruff lint/format and the 19-package lock check passed. All 25 deterministic fixtures retained their expected outcomes. A temporary bootstrap test rebuilt disposable artifacts from the tracked scenario bank; the deployed weights, selection and evaluation JSON remained frozen. Confirm the latest local checkpoint via git log -1.


## Environment

Windows 11 x64 on Intel Core i7-1360P with 16 logical processors and about 16 GB RAM (Phase 1 inventory). Phase 2 rechecked project-local uv 0.13.12, project CPython 3.11.9, global Python 3.14.7, Docker daemon 29.10.1 and Compose v5.8.1. The five original tests passed before edits. Existing .venv, .tools, pyproject.toml and uv.lock were reused. No installation, global configuration or dependency changes.

## Historical Phase 2 verification evidence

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

## Submission handoff

Phase 7A completed frontend usability enhancements on `phase7-ui-enhancement`. Interactive Audit Lab integration (Phase 7B), post-7B Docker timing re-verification, candidate metadata, repository access, coordinator SHA clarification and the final freeze remain pending. [Model card](MODEL_CARD.md) · [Dataset card](DATASET_CARD.md)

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
