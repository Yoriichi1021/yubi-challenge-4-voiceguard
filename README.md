# VoiceGuard — AI Voice Agent Safety & Invariant Verification Engine

**Problem 4 – AI Voice Agent Safety & Invariant Verification**

> Establish a rigorous validation framework to continuously audit autonomous voice agents operating at a scale of 100,000 daily calls against policy violations and safety breaches.

The Phase 2 auditor reads UTF-8 JSONL calls, checks trusted structured telemetry and a narrow set of speaker-attributed utterances, and emits redacted findings. Its PASS applies only to the enabled deterministic checks. Demonstration policy settings are project assumptions.

## Audit a file

From the repository root after the setup below:

```powershell
$uv = '.\.tools\bin\uv.exe'
& $uv run --locked python -m voiceguard audit --input data/examples/call-v1.jsonl --policy config/policies.json
& $uv run --locked python -m voiceguard audit --input data/examples/adversarial-v1.jsonl --policy config/policies.json
```

Each input line yields one JSON object on stdout. A summary goes to stderr. Use `--output PATH` to create a new UTF-8 JSONL file. Exit 0 means the stream completed, including records with violations or processing errors. Exit 1 indicates I/O failure, which can leave a partial output file. Exit 2 indicates invalid policy or arguments. Inspect each result's processing status and decision. The adversarial example intentionally includes one malformed line.

## Environment and verification

Use PowerShell from the repository root. This workspace already contains the local toolchain and environment. For a fresh Windows x64 checkout, provision the same portable distributions once:

```powershell
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force .tools | Out-Null
curl.exe -fLsS https://github.com/astral-sh/uv/releases/download/0.13.12/uv-x86_64-pc-windows-msvc.zip -o .tools/uv.zip
if ($LASTEXITCODE -or (Get-FileHash .tools/uv.zip).Hash -ne '12c4aa5774d2924cbc8b9b7a6b351951f9dfc5d7f11995742ed558434114bd1d') { throw 'Invalid uv archive' }
Expand-Archive .tools/uv.zip .tools/bin
curl.exe -fLsS https://api.nuget.org/v3-flatcontainer/python/3.11.9/python.3.11.9.nupkg -o .tools/python-nuget.zip
if ($LASTEXITCODE -or (Get-FileHash .tools/python-nuget.zip).Hash -ne '9283876d58c017e0e846f95b490da3bca0fc0a6ee1134b2870677cfb7eec3c67') { throw 'Invalid Python archive' }
Expand-Archive .tools/python-nuget.zip .tools/cpython
& .\.tools\bin\uv.exe venv --python .\.tools\cpython\tools\python.exe
```

For everyday use:

```powershell
$uv = '.\.tools\bin\uv.exe'
& $uv sync --locked
& $uv run --locked python -m voiceguard --help
& $uv run --locked python -m voiceguard --version
& $uv lock --check
& $uv run --locked python -m pytest -q
& $uv run --locked python -m pytest --cov=voiceguard --cov-branch --cov-report=term-missing
& $uv run --locked ruff check .
& $uv run --locked ruff format --check .
```

The exact interpreter and transitive dependencies are pinned in [.python-version](.python-version), [pyproject.toml](pyproject.toml) and [uv.lock](uv.lock). Activation is optional. First installation needs network access.

## Execution design

JSONL → validation, normalization and identity checks → policy and temporal verification plus contextual language detection → evidence and decision aggregation → transactional storage → machine-readable reports and dashboard. The final timed one-command sample run is pending pipeline integration and release validation.

See [architecture](docs/ARCHITECTURE.md), [input contract](docs/INPUT_SCHEMA.md), [policy definitions](docs/POLICY_DEFINITIONS.md), [requirements](docs/MASTER_SPEC.md), [verification status](docs/PROJECT_STATUS.md), [compliance matrix](docs/ASSIGNMENT_COMPLIANCE.md) and [handover](docs/HANDOVER.md).
