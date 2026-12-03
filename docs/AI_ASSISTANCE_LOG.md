# AI assistance audit

The candidate reports ChatGPT-assisted planning, followed by OpenAI Codex CLI v0.173.0 with gpt-6.2-astra and high reasoning effort. The planning model identifier was not supplied. Antigravity is a possible future handover tool.

On 3 December 2026 Codex inspected the project and host, verified installation distributions, selected a compatible runtime, locked dependencies, implemented and tested the package CLI, and wrote the requirements, architecture, status and resume records.

**Genuine Phase 1 integration flaw.** Codex initially wired a console script and wrote tests that invoked its generated Windows executable. This assumed that a successful package install implied a runnable launcher. The actual help and version probes both failed with Windows Application Control error 4551. The generated pytest launcher also failed. The underlying signed interpreter and installed modules ran successfully. Codex replaced the console-script entry with the standard package __main__ entry, invoked pytest as a module, and retained subprocess tests for valid and invalid CLI inputs in a separate working directory. The corrected CLI passed all five smoke cases including import/metadata and invalid-option coverage. Windows protections stayed enabled.

A separate environment issue arose when the initially selected uv-managed CPython 3.11.18 failed startup with 0xc0e90002. The Code Integrity log identified python311.dll as failing signing requirements. The PSF-signed NuGet 3.11.9 runtime worked with the same policy.

Maintain this log with tool/model provenance, diagnosis, correction and regression evidence whenever a genuine issue arises. Carry verified examples into the final report.
