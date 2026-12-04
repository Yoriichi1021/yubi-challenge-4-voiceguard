# Resume VoiceGuard

Phase 3 is verified. Reuse the frozen combined model in this workspace. Validation macro F1 was 0.902, held-out macro F1 was 0.735, and the challenge matched 12/19 expected decisions. See the model card before interpreting a hybrid PASS. Next planned work, upon separate authorization, is Phase 4.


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

## Phase 4 integration points

- From the repository root, experiment.selected_model() validates output/semantic/selection.json and loads the selected gzip JSON. Keep one Detector per worker for its lifetime. On a fresh checkout use the README bootstrap command. No external service or Python object deserialization is required.
- Decode with validation.parse_call(raw_bytes, policy.limits). hybrid.audit_hybrid(call, policy, model) preserves the deterministic engine result and appends semantic findings. The default CLI audit mode remains deterministic. For direct scored inference use model.predict([Window(speaker, text, previous_speaker, previous), ...]); a single-element list handles one utterance.
- Hybrid code processes up to 64 windows per batch. Keep source order, speaker identity and call isolation when batching. Treat models as read-only. Thread sharing has not been stress-tested. Explicitly bound worker count/native thread counts and benchmark contention before selecting a concurrency strategy.
- Persist audit_id, deterministic_audit_id, revision, policy_version/fingerprint, engine_version, model_fingerprint, settings_fingerprint, coverage, processing_status, decision, severity, diagnostics and all findings with stable source references. Hybrid audit_id binds the hybrid version, deterministic audit ID, model and settings. Findings carry review band, score, thresholds and model version where applicable. Avoid storing raw text. A retry under the same configuration may complete a previously partial result. Define transaction and retry semantics before claiming uniqueness.
- A malformed record yields ERROR with null decision. Missing model/failed prediction produces partial coverage and a review finding; existing confirmations remain authoritative. Multiple findings may concern the same turn. Phase 4 owns bounded work submission, backpressure, per-record failure isolation, transactional SQLite, revision-aware idempotency, replay and machine-readable reporting. Preserve the 146 passing tests, especially the lifecycle, scope and severity regressions.


No remote is configured. Use git log and git status to identify the current checkpoint and local changes. Deadline is 5 December 2026 at 14:00 IST. Track the coordinator's final SHA clarification separately.
