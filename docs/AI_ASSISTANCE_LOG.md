# AI assistance audit

The candidate reports ChatGPT-assisted planning, followed by OpenAI Codex CLI v0.173.0 with gpt-6.2-astra and high reasoning effort. The planning model identifier was not supplied. Antigravity is a possible future handover tool.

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
