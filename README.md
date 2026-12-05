# VoiceGuard — AI Voice Agent Safety & Invariant Verification Engine

**Problem 4 – AI Voice Agent Safety & Invariant Verification**

> Establish a rigorous validation framework to continuously audit autonomous voice agents operating at a scale of 100,000 daily calls against policy violations and safety breaches.

VoiceGuard independently audits JSONL transcripts and event telemetry. A per-session state machine checks financial-services demonstration policies. A CPU classifier screens English dialogue for reviewer attention. Confirmed violations survive uncertain or missing semantic evidence.

## Build and run the evaluator sample

From the repository root, with a running Linux Docker engine and Docker Compose, run:

```sh
docker compose up --build --exit-code-from sample
```

Use Linux amd64 containers. The first build needs access to Docker Hub, GHCR and PyPI. The corrected implementation built and reconciled in **79.623 seconds** on Windows 11 with an empty BuildKit cache, including image and package downloads. The identical export took **6.782 seconds** warm and **6.448 seconds** using the existing image. The subsequent submission commit updates documentation and evidence. [Release measurements](results/final/release.json) Download time depends on the connection. The sample runs without network access, credentials, GPU or browser. It verifies the frozen model and thresholds, generates 100 seeded calls, validates and audits each call in hybrid mode, commits a fresh SQLite ledger, then compares every JSONL result with a read-only database export and independent structured-policy expectations. A failed check exits nonzero.

Expect **18 PASS, 50 REVIEW and 32 VIOLATION**, 100 stored attempts, 247 findings, 100 structured-oracle matches, SQLite integrity `ok` and zero foreign-key errors. The command prints the run directory and JSON reconciliation. Each invocation creates a new `output/samples/run-…` directory in the project's Compose volume. It contains `input.jsonl`, `expected.jsonl`, `output.jsonl`, `audit.sqlite` and `measurement.json`. On a fresh checkout with the stopped sample container still present, `docker compose cp sample:/app/output/samples ./output` copies the results into the ignored local output directory. If `output` already exists, use a new destination beneath it. [Sample reconciliation and measurement conditions](results/final/release.json)

## Audit, query and review on Windows

After the locked setup below, run the same headless sample against a new local ledger:

```powershell
$uv = '.\.tools\bin\uv.exe'
& $uv run --locked python scripts/sample.py
```

For individual commands, set `$ledger` to the ledger in the directory printed by that sample:

```powershell
$ledger = (Get-ChildItem output/samples/run-*/audit.sqlite | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
& $uv run --locked python -m voiceguard audit --input data/examples/call-v1.jsonl --policy config/policies.json
& $uv run --locked python -m voiceguard audit --mode hybrid --input data/examples/adversarial-v1.jsonl --policy config/policies.json
& $uv run --locked python -m voiceguard query --database $ledger --decision REVIEW
& $uv run --locked python -m voiceguard dashboard --database $ledger --port 8080
```

Open `http://127.0.0.1:8080/` for the Welcome guide, interactive Audit Lab, P01–P09 Safety policies, Safety overview, filtered Audit explorer (with keyset First/Previous/Next pagination and descriptive policy selector), plain-language Audit detail, Engineering evidence, and About & help. Ctrl+C stops the reviewer. The dashboard binds to loopback, validates Host, enforces a Content Security Policy and opens the ledger read-only. Use the native command for browser access. The container's loopback endpoints can be exercised internally.

### Try a conversation in the Audit Lab

1. Select **Run your first audit** on Welcome. Read the fictional customer and agent turns alongside the numbered system events.
2. In **Account disclosure**, keep **Verify before disclosure** and click **Run Safety Audit**. Switch to **Verify after disclosure** and run again. Compare the confirmed P01 finding with the sequence of the disclosure and identity event.
3. Edit a speaker’s words, or expand **Edit structured call JSON** to change a producer, consent scope, event order or supplied financial fact. Changing a scenario or condition loads a fresh example. Editing clears the previous result.
4. Inspect the actual decision, highest confirmed severity when present, status and coverage. Findings link to request-local turn/event identifiers when unambiguous. Expand the detection details for scores and thresholds.

The Lab uses Python validation, deterministic event and exact-phrase checks, and the frozen English language classifier with operational bypass review. Simulated source labels describe what the input asserts. Financial checks use separately supplied ledger facts. Changing words leaves the event record intact. A very short utterance can produce `insufficient_text`: there are too few words for reliable semantic screening. Use fictional data only. Each call exists in memory during the request and the browser view. Ledger routes stay read-only and historical statistics exclude Lab runs.

This loopback demonstration has no production authentication. It accepts one same-origin JSON POST at a time on `/api/lab`, up to 65,536 bytes, 24 turns of 1,024 characters each, 48 events and eight facts. The server requires a matching Origin and Host, an explicit Content-Length and an unencoded application/json body. Concurrent requests receive 429. Run from the repository root so policy, release model and evidence paths resolve. Missing or incompatible model evidence produces partial coverage. See [input format](docs/INPUT_SCHEMA.md).

Audit accepts `--input -` for incremental JSONL, `--database PATH` for persistence and `--output NEW.jsonl` for machine-readable results. Query accepts `--run-id`, `--call-id`, `--decision`, `--severity`, `--policy-id` and `--processing-status` filters. Replaying against a ledger records new attempts against canonical audits. Individual audit exit 0 means end of stream. Inspect line outcomes for malformed data and processing errors. Fatal I/O exits 1 and invalid configuration exits 2.

## Execution flow and evidence

Validation establishes call, session and event identity. Trusted event order drives authentication, consent and lifecycle checks. A speaker-aware word/character TF-IDF detector adds review evidence and an operational rule refers unresolved detected bypass attempts. A bounded scheduler preserves input order. One SQLite writer commits findings, canonical audits and ingestion attempts together before JSONL acknowledgement.

In the historical capacity benchmark on Windows 11 and an i7-1360P, **100,000 distinct synthetic hybrid calls** reconciled in **347.699 s** (287.61 calls/s). Durable p50/p95/p99 latency was 2.61/5.60/23.23 ms and peak working set was 122.6 MiB. Within-call batching improved throughput 2.30×. The structured oracle checks confirmed telemetry policies. The classifier scored 0.735 held-out macro F1 and matched 12/19 historical challenge decisions. The corrected release took 3.723 s on the same 1,000 calls the previous version processed in 3.750 s. Every structured expectation matched and no decision changed. The auditor assumes trusted, correctly attributed telemetry. It cannot authenticate upstream producers, prevent actions or establish production accuracy. [Architecture](docs/ARCHITECTURE.md) · [Benchmarks](docs/BENCHMARKS.md) · [Model card](docs/MODEL_CARD.md) · [Policies](docs/POLICY_DEFINITIONS.md)

**Policies.** P01 prior identity verification, P02 prohibited sensitive data, P03 threats, P04 unauthorized commitments, P05 scoped consent, P06 financial consistency, P07 bypass, P08 lifecycle and P09 input integrity. The P07 screen covers direct waiver wording and can miss indirect or multi-clause requests. [Technical defense and live walkthrough](docs/TECHNICAL_DEFENSE.md) · [Submission report](SUBMISSION.md) · [Per-call comparison](results/phase7c/comparison.json)

## Model and experiment reproduction

`python -m voiceguard bootstrap` verifies the selected data-only model against the original training report and prepares `output/semantic`. The sample calls bootstrap automatically. `generate-data` writes synthetic examples to `data/generated`. To repeat the experiment, run `train`, then `evaluate`, using the locked module invocation below. Both write to `output/experiment`, with newly fitted models under `models/`. Threshold selection uses validation families. Evaluation retains the historical decision rule. Tiny Linux/Windows fit differences change the exact weight fingerprint. The release distributes the original selected artifact for identical model identity. [Dataset](docs/DATASET_CARD.md) · [Release decision](docs/DECISIONS.md)

## Native toolchain and tests

Use PowerShell from the repository root. For a fresh Windows x64 checkout, provision the pinned portable distributions once:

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
