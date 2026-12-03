# Resume VoiceGuard

VoiceGuard independently audits autonomous voice agents. Phase 1 is verified. The executable surface is the installed package information CLI; the JSONL record is a design example. Next implementation phase, when explicitly authorized, is **Phase 2 — Deterministic safety and invariant engine**.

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

README.md contains fresh-machine setup. The pinned PSF runtime is local because Windows blocked the uv-managed build. Existing work is in src/voiceguard and tests/test_smoke.py. Consult INPUT_SCHEMA.md, POLICY_DEFINITIONS.md and ARCHITECTURE.md before implementing rules. Preserve trust boundaries, deterministic severity and isolation from ML/UI. DECISIONS.md explains trade-offs. Update AI_ASSISTANCE_LOG.md, ASSIGNMENT_COMPLIANCE.md, status and this handover as evidence changes.

Git has no author identity. Candidate must supply repo-local user.name and user.email before the first commit. Check staged contents and verification before committing. No remote exists. Track final-SHA clarification separately. Deadline is 5 December 2026 at 14:00 IST.
