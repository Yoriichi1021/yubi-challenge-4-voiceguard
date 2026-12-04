# VoiceGuard — AI Voice Agent Safety & Invariant Verification Engine

**Problem 4 – AI Voice Agent Safety & Invariant Verification**

> Establish a rigorous validation framework to continuously audit autonomous voice agents operating at a scale of 100,000 daily calls against policy violations and safety breaches.

VoiceGuard audits UTF-8 JSONL calls against configurable financial-services demonstration policies. The default deterministic mode verifies trusted telemetry and narrow speaker-attributed patterns. Hybrid mode adds English semantic screening, with uncertain findings routed to review.

## Audit a file

From the repository root after the setup below:

```powershell
$uv = '.\.tools\bin\uv.exe'
& $uv run --locked python -m voiceguard audit --input data/examples/call-v1.jsonl --policy config/policies.json
& $uv run --locked python -m voiceguard audit --input data/examples/adversarial-v1.jsonl --policy config/policies.json
```

Each input line yields one JSON object on stdout. A summary goes to stderr. Use `--output PATH` to create a new UTF-8 JSONL file. Exit 0 means the stream completed, including records with violations or processing errors. Exit 1 indicates I/O failure, which can leave a partial output file. Exit 2 indicates invalid policy or arguments. Inspect each result's processing status and decision. The adversarial example intentionally includes one malformed line.

## Run the hybrid auditor

From a fresh locked checkout, generate the demonstration input and prepare the model once. In the existing workspace the frozen artifacts under output/semantic are ready for use.

```powershell
$uv = '.\.tools\bin\uv.exe'
& $uv run --locked python -m voiceguard generate-data
& $uv run --locked python -m voiceguard train
& $uv run --locked python -m voiceguard audit --mode hybrid --input data/generated/challenge-calls.jsonl --policy config/policies.json
& $uv run --locked python -m voiceguard evaluate
```

Training and evaluation refresh their respective JSON evidence. The recorded model achieved 0.735 held-out macro F1 and matched 12/19 challenge decisions. The challenge includes a missed agent bypass that received PASS. [Model card](docs/MODEL_CARD.md) · [Dataset card](docs/DATASET_CARD.md)

## Persist, replay and query

From the repository root, choose a database in an existing directory. Reuse that path across runs. The second audit below processes a subsequent batch. Repeating either command records another attempt for each line.

```powershell
$uv = '.\.tools\bin\uv.exe'
& $uv run --locked python -m voiceguard audit --input data/examples/call-v1.jsonl --policy config/policies.json --database output/audits.sqlite
& $uv run --locked python -m voiceguard audit --mode hybrid --input data/examples/adversarial-v1.jsonl --policy config/policies.json --database output/audits.sqlite --workers 4 --max-in-flight 8
& $uv run --locked python -m voiceguard query --database output/audits.sqlite --run-id 2 --decision VIOLATION --policy-id P02 --output output/review.jsonl
```

Use `--input -` for UTF-8 JSONL on stdin. The default single worker commits and emits each line as it arrives. Concurrent mode drains the remaining window at EOF. Query accepts the emitted pseudonymous `--call-id`, plus `--processing-status` and `--severity`. Omit `--output` for stdout. Persistent audits write a JSON run summary to stderr. The hybrid operational policy now sends unresolved detected bypass attempts to REVIEW. Historical evaluation still reproduces the original decision rule. [Storage and metrics](docs/ARCHITECTURE.md) · [Measured systems runs](results/phase4/systems.json)

## Environment and verification

The full-system hybrid benchmark committed 100,000 distinct synthetic calls in 347.699 s (287.61 calls/s). Run a 100-call smoke check from the root with `.\.tools\bin\uv.exe run --locked python results/phase5/benchmark.py --size 100 --directory output/reproduction/smoke`. It writes the timing and ledger reconciliation to measurement.json in that directory. [Workload, configuration comparison and reproduction commands](docs/BENCHMARKS.md)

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

## Browse the safety reviewer dashboard

From the repository root, launch the read-only localhost reviewer against a persisted SQLite ledger:

```powershell
$uv = '.\.tools\bin\uv.exe'
& $uv run --locked python -m voiceguard dashboard --database output/phase5/smoke/audit.sqlite --port 8080
```

Then open `http://127.0.0.1:8080/`. To generate a small demonstration ledger on a fresh checkout first, run `.\.tools\bin\uv.exe run --locked python results/phase5/benchmark.py --size 100 --directory output/reproduction/smoke` (after copying or bootstrapping `output/semantic`) and point `--database` to `output/reproduction/smoke/audit.sqlite`. To inspect the full daily capacity ledger, pass `--database output/phase5/daily/audit.sqlite` (or `output/phase5/mixed/audit.sqlite` for replay and invalid-record demonstrations).

The reviewer binds only to `127.0.0.1`, validates the `Host` header, enforces a strict Content Security Policy, opens SQLite in read-only mode (`?mode=ro`), and provides four views: **Overview** (distinct calls, canonical audits vs. attempts, decision/severity/policy charts, recent runs), **Audit explorer** (reference-prefix search, decision/severity/policy/run/unresolved-bypass filters, keyset pagination of 25 rows), **Audit detail** (redacted evidence, findings pagination, versions and fingerprints), and **Engineering evidence** (benchmark, latency, batching, model F1, human-review workload limits, and verification counts loaded from `results/`). Static assets live under `src/voiceguard/web/`.

## Execution design

JSONL → validation, normalization and identity checks → policy and temporal verification plus contextual language detection → evidence and decision aggregation → transactional storage → machine-readable reports, query/export and local read-only dashboard. The Docker packaging and final timed release command remain pending Phase 7.

See [architecture](docs/ARCHITECTURE.md), [input contract](docs/INPUT_SCHEMA.md), [policy definitions](docs/POLICY_DEFINITIONS.md), [requirements](docs/MASTER_SPEC.md), [verification status](docs/PROJECT_STATUS.md), [compliance matrix](docs/ASSIGNMENT_COMPLIANCE.md) and [handover](docs/HANDOVER.md).
