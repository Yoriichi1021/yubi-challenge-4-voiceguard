# Resume VoiceGuard

Phase 2 delivers the sequential deterministic auditor. Next authorized work must be explicitly requested. The next planned phase is **Phase 3 — Lightweight AI safety detection**.

1. Read AGENTS.md.
2. Read docs/MASTER_SPEC.md.
3. Read docs/PROJECT_STATUS.md.
4. Read docs/HANDOVER.md.
5. Read docs/IMPLEMENTATION_PLAN.md.
6. Inspect Git status and existing implementation.
7. Execute appropriate verification commands.
8. Continue only the authorized incomplete phase.

Use the same repository root. In PowerShell:

```powershell
$uv = '.\.tools\bin\uv.exe'
git status -sb
& $uv lock --check
& $uv sync --locked
& $uv run --locked python -m voiceguard --version
& $uv run --locked python -m pytest -q
& $uv run --locked ruff check .
& $uv run --locked ruff format --check .
```

README.md contains fresh-checkout setup and the two example audit commands. The Phase 1 checkpoint exists and Git identity is configured.

## Phase 3 integration points

- Load a validated Policy with policy.load_policy(path). Pass its limits and UTF-8 record bytes to validation.parse_call. The returned frozen Call has immutable typed turns/events/facts. Input array order is preserved for access; use validated sequence evidence when interpreting context.
- Each Turn exposes turn_id, speaker, text, timestamp and sequence. Use domain.reference("turn", turn_id) for a public locator. Do not persist raw transcripts, secrets or source identifiers.
- engine.audit_call(call, policy) is pure per-call verification. It returns an immutable Result and tuple of Findings. See POLICY_DEFINITIONS.md for current exact patterns, event types, grants, lifecycle and financial checks. No model access is needed.
- Reuse Finding and Classification. Join new semantic findings to the existing findings tuple before calling engine.aggregate. Use UNCERTAIN for abstention or insufficient evidence. A model's safe output adds no contradicting confirmation. Keep ERROR unprocessable, preserve prior confirmed findings and derive the combined severity across the full tuple. When implementing Phase 3, version the combined coverage and audit identity with the model and thresholds. The current engine identifier covers deterministic runs only.
- Phase 3 owns contextual paraphrases, threats, promises, PII requests and bypass/refusal attribution beyond the narrow deterministic cases, uncertainty calibration and independent held-out evaluation. SQLite, workers, release benchmarks and dashboard remain later work.
- Keep all 123 current cases passing, including the two terminal-boundary regressions, before adding semantic integration tests. Use the coverage command in README. Test train/evaluation separation and that an uncertain or safe model result preserves confirmed findings.

No remote is configured. Use git log and git status to identify the current checkpoint and local changes. Deadline is 5 December 2026 at 14:00 IST. Track the coordinator's final SHA clarification separately.
