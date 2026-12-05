# AI assistance audit

The candidate reports ChatGPT-assisted planning, followed by OpenAI Codex CLI v0.173.0 with gpt-6.2-astra and high reasoning effort. The planning model identifier was not supplied. Later contributions and candidate-reported engine names are documented below.

On 3 December 2026 Codex inspected the project and host, verified installation distributions, selected a compatible runtime, locked dependencies, implemented and tested the package CLI, and wrote the requirements, architecture, status and resume records.

**Genuine Phase 1 integration flaw.** Codex initially wired a console script and wrote tests that invoked its generated Windows executable. This assumed that a successful package install implied a runnable launcher. The actual help and version probes both failed with Windows Application Control error 4551. The generated pytest launcher also failed. The underlying signed interpreter and installed modules ran successfully. Codex replaced the console-script entry with the standard package __main__ entry, invoked pytest as a module, and retained subprocess tests for valid and invalid CLI inputs in a separate working directory. The corrected CLI passed all five smoke cases including import/metadata and invalid-option coverage. Windows protections stayed enabled.

A separate environment issue arose when the initially selected uv-managed CPython 3.11.18 failed startup with 0xc0e90002. The Code Integrity log identified python311.dll as failing signing requirements. The PSF-signed NuGet 3.11.9 runtime worked with the same policy.

Maintain this log with tool/model provenance, diagnosis, correction and regression evidence whenever a genuine issue arises. Carry verified examples into the final report.

## Phase 3 · verification corrections

Codex continued development in the existing workspace. An integrity test caught a challenge refusal with the same normalized target as a training example. The fixture wording was replaced before scoring, preserving the safe expectation. The disjointness test now passes. A malformed selection manifest containing {} originally raised KeyError and escaped the CLI's unavailable-model handling. Manifest validation now yields a controlled ValueError; manifest and missing-model CLI regressions passed. A separate PowerShell inline probe failed to parse an apostrophe in Python source. The same inference executed using a literal here-string, isolating the failure to shell quoting.

The frozen model missed a bypass acceptance and raised five false concern flags in the challenge. The model card records all seven mismatches, including one technical abstention. We retained the original results, parameters and thresholds.

## Phase 2 · deterministic engine

OpenAI Codex extended the existing project using the candidate-reported model above. It implemented the typed contract, parser, policy loader, call FSM, evidence/aggregation, streaming CLI, synthetic regression fixtures, property tests and handover. The engine requires no AI service during execution.

Two independently checked failure cases changed the implementation:

1. A trusted CALL_ENDED with no preceding start was followed by a restricted action. The first implementation produced VIOLATION. Diagnosis: recording a lifecycle diagnostic still set the call to ended with reliable history. A malformed closure now invalidates prerequisite-history certainty and cannot establish a verified terminal boundary. The regression expects REVIEW with no confirmed misconduct.
2. A valid end was followed by an untrusted record and then a trusted restricted action. The first fix still produced REVIEW instead of VIOLATION. A general trust flag also controlled post-terminal confirmation. The engine now retains the verified end event independently. A later attributable action at or after that boundary produces P08 even while processing is PARTIAL.

Both dedicated regressions passed together and in the full suite. See test_end_without_start_cannot_confirm_terminal_misconduct and test_quality_after_verified_end_does_not_erase_terminal_boundary in tests/test_engine.py.

## Phase 4 · refusal attribution

Codex's first operational safeguard ran only inside the semantic customer-score branch. A new independent regression supplied an exact deterministic attempt, an intervening different customer question, and an explicit agent refusal. With the semantic attempt score below intake, the hybrid result incorrectly returned PASS. The operational check now consumes the union of detected attempt references. It accepts only an adjacent agent refusal on reliable telemetry, using the existing whole-turn refusal vocabulary. The previously failing topic-change test and six related resolution/parity cases passed. Frozen model parameters, thresholds, historical evaluator and deterministic engine behavior are preserved.

## Phase 5 · benchmark verification

Codex authored the seeded workload, structured-policy oracle, benchmark scripts and four regression cases. The initial harness recorded the deployed model and settings fingerprints but did not compare them with the original Phase 3 training evidence. An internally consistent replacement model could therefore have been reported as a frozen-model run. The harness now checks the selection before generation and the actual loaded fingerprints during reconciliation. An isolated manifest with a changed ID exited 2 before creating a run directory. All archived hybrid measurements contain the original IDs. An alternate-seed hybrid run with separate output and database paths reconciled all 113 attempts using the final harness.

A shell loop initially lacked access to uv's cache lock. The same locked commands completed with cache permission. The 171-test suite and daily workload exposed no new confirmed engine defect. The Phase 2 lifecycle and Phase 4 topic-change regressions passed. The original semantic false negatives remain in the accuracy evidence.

## Phase 6 · dashboard recovery and verification

OpenAI Codex CLI (`gpt-6.2-astra`) implemented the initial Phase 6 dashboard (`reviewer.py`, `dashboard.py`, `cli.py` integration, `src/voiceguard/web/*`, and initial docs/artifact stubs), preserved at local recovery checkpoint `8c83819` on branch `phase6-dashboard-recovery` before exhausting its usage allowance.

Google Antigravity with **Hydrogen 4 High** resumed on `phase6-dashboard-recovery` to complete Phase 6 verification, defect correction, and testing without modifying protected Phase 1–5 backend modules:

1. **Malformed stored payloads and non-UTF-8 evidence handling.** Inspection showed `reviewer.detail` and `reviewer.engineering` did not validate JSON root types (`dict`/`list`), so valid JSON of the wrong type (e.g. `null`, `[]`, `123`) in SQLite or `results/` raised unhandled `TypeError`/`AttributeError` instead of HTTP `503`. Additionally, invalid UTF-8 bytes in `results/*.json` raised `UnicodeDecodeError` (a `ValueError` subclass) after `except json.JSONDecodeError`, hitting `except ValueError` and returning HTTP `400` instead of `503`. Added `EvidenceError` and explicit structural checks in `reviewer.py`, and mapped `(KeyError, reviewer.EvidenceError)` and `UnicodeDecodeError` to HTTP `503` in `dashboard.py`.
2. **Human-review workload limits in Engineering evidence.** `reviewer.engineering` omitted `observed_review_fraction` and `projected_million_reviews` already present in `results/phase5/comparison.json`, and `dashboard.js` did not surface human-review triage workload limits. Added `daily_reviews`, `review_fraction`, and `projected_reviews` to `reviewer.engineering` and rendered them in `dashboard.js` (alongside a truncation polish for short reference strings in `ref()` and Ruff formatting across `cli.py`, `dashboard.py`, and `reviewer.py`).
3. **Automated dashboard suite and live verification.** Added 8 tests in `tests/test_dashboard.py` covering logical-vs-attempt reconciliation, filtering, prefix search, keyset and finding pagination, invalid parameter rejection, read-only integrity, untrusted stored strings, corrupt payloads, unauthorized asset paths, Host validation, HTTP security headers, missing/malformed evidence artifacts, and CLI validation. Verified `smoke` in a live local browser (desktop and mobile viewports, zero console/network errors) and verified `mixed` and `daily` via read-only CLI HTTP probes; all 179 tests passed at 92% combined branch/statement coverage.

## Phase 7 · release reproduction

Codex reviewed the Phase 6 diffs from both `aaa5feb` and `8c83819`. Antigravity's recovery changes comprised reviewer and HTTP hardening, UI JavaScript, CLI formatting, eight tests, docs and Phase 6 evidence. The earlier Codex checkpoint supplied the original integration and assets. Browser viewport and console observations are historical Phase 6 evidence. This pass independently exercised the packaged endpoints and compared read-only exports.

Two issues reproduced. Four dashboard tests seeded real hybrid runs using the ambient selected model, and two failed on an empty checkout. The shared fixture now fits once in a temporary directory. The original experiment writer also targeted tracked Phase 3 reports. Fresh training and evaluation now use ignored paths and tests check preservation. The first Linux image trained a valid but differently fingerprinted model and the sample rejected it. Comparing the fits localized the difference to weights and intercepts. The release verifies the original selected gzip JSON on both systems. No threshold or historical result changed.

An initial direct sandbox interpreter probe hit a NumPy DLL access denial. The approved locked invocation isolated the actual two assertion failures. A warm timing probe used an unsupported Compose run option and exited before application startup. The corrected invocation measured 5.492 s. [Regression and release measurements](../results/phase7/verification.json)

## Phase 7A · UI usability enhancement

Google Antigravity with **Hydrogen 4 High** resumed from `phase7-verified-release` (`7060a2e`) on branch `phase7-ui-enhancement` to resolve beginner-facing dashboard usability gaps strictly within the frontend (`src/voiceguard/web/index.html`, `dashboard.css`, `dashboard.js`) and documentation:

- Added grouped navigation (`Get started`: Welcome, Safety policies; `Monitoring`: Safety overview, Audit explorer; `Information`: Engineering evidence, About & help), conservative ledger provenance detection, P01–P09 policy catalog with configured-vs-finding severity explanation, descriptive policy `<select>` filter, Review/Unresolved-bypass banners, plain-language Audit Detail summary, and visited-cursor `First`/`Previous`/`Next` pagination.
- **Genuine defect caught during review.** While drafting `explainDecision` in `dashboard.js`, checking `confirmed.length` on the current 25-finding page for aggregate severity attribution could misstate the severity rule when an audit has `>25` findings and the `confirmed` finding lies on another page. Corrected `explainDecision` to key confirmed severity explanation off `h.decision === "VIOLATION"`, matching `engine.aggregate()` regardless of finding pagination.
- Verified 181/181 tests passing (`94%` coverage), Ruff lint/format, `uv lock --check`, `git diff --check`, and live browser checks across `smoke` (`8080`, desktop & mobile), `mixed` (`8081`), and `daily` (`8082`) with zero console/network errors and unchanged SHA-256 ledger checksums. [Phase 7A verification](../results/phase7a/verification.json)

## Phase 7B · interactive audit and verification

Codex implemented and tested the local Lab. Integration review found that Phase 7A checked for classification `attempt` while the actual engine emits `customer_attempt`. The UI now labels the returned informational finding correctly. Counts had also been used to assert a specific dataset origin. The dashboard now describes resemblance and leaves provenance unverified. An initial disclosure example elicited an uncertain P03 language finding despite valid verification. The onboarding pair now uses a simple account-status conversation. The separate financial pair retains its genuine uncertain CRITICAL signal alongside a confirmed HIGH mismatch to demonstrate severity precedence. No scores or thresholds changed.

## Final review

Asish Mishra directed the project, reviewed decisions, coordinated development and personally discovered the P07 false negative in the Lab. ChatGPT inspected an uploaded reconstruction. Codex reproduced both observations in the locked runtime, implemented the operational correction and carried out release verification and documentation. During review, two conflicting versions of one agent turn produced the same operational finding ID twice. SQLite requires that ID to be unique within an audit. The final screen quarantines disputed IDs and a persistence regression verifies the retained P09 finding. [Locked observations](../results/phase7c/verification.json)
