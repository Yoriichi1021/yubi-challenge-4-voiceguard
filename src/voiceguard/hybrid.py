"""Append probabilistic evidence to the immutable deterministic audit."""

from contextlib import nullcontext
from dataclasses import dataclass

from .corpus import LABELS, Window
from .domain import (
    Call,
    Classification,
    Finding,
    Result,
    Severity,
    Turn,
    digest,
    reference,
)
from .engine import REFUSALS, aggregate, audit_call
from .policy import Policy
from .semantic import VERSION, Detector

RULES = ("sensitive", "threat", "commitment", "bypass", "bypass")
REVIEW_POLICY = "unresolved-bypass-1"


@dataclass(frozen=True)
class SemanticFinding(Finding):
    score: float | None
    band: str
    thresholds: tuple[float, ...]
    model_version: str


@dataclass(frozen=True)
class HybridResult(Result):
    deterministic_audit_id: str = ""
    model_fingerprint: str | None = None
    settings_fingerprint: str | None = None
    operational_policy: str | None = None
    model_version: str | None = None


def windows(turns):
    ordered = sorted(set(turns), key=lambda t: (t.sequence or 0, t.turn_id))
    if (
        any(t.sequence is None for t in ordered)
        or len({t.sequence for t in ordered}) != len(ordered)
        or len({t.turn_id for t in ordered}) != len(ordered)
    ):
        raise ValueError("ambiguous_turn_order")
    previous = None
    for turn in ordered:
        if turn.speaker in ("agent", "customer"):
            yield (
                turn,
                Window(
                    turn.speaker,
                    turn.text,
                    previous.speaker if previous else "",
                    previous.text if previous else "",
                ),
            )
        previous = turn


def audit_hybrid(
    call: Call,
    policy: Policy,
    model: Detector | None,
    *,
    operational: bool = True,
    batch_size: int = 64,
    prediction_lock=None,
) -> HybridResult:
    if not 1 <= batch_size <= 64:
        raise ValueError("invalid inference batch size")
    base = audit_call(call, policy)
    model_id = model.model_id if model else None
    settings = model.settings_id if model else None
    identity_parts = ["hybrid-1", base.audit_id, model_id, settings]
    if operational:
        identity_parts.append(REVIEW_POLICY)
    identity = digest(identity_parts)
    findings = list(base.findings)
    coverage = "deterministic and English semantic screening"

    def note(rule, origin, reason, band, score=None, thresholds=(), attempt=False):
        ref = (
            reference("turn", origin.turn_id)
            if isinstance(origin, Turn)
            else base.call_id
        )
        findings.append(
            SemanticFinding(
                digest([identity, rule.id, ref, band, reason]),
                base.call_id,
                rule.id,
                policy.version,
                rule.type,
                Severity.INFO if attempt else rule.severity,
                Classification.ATTEMPT if attempt else Classification.UNCERTAIN,
                "operational_review" if band == "unresolved" else "semantic_tfidf",
                ref,
                "[content withheld]",
                reason,
                "Inspect the referenced evidence in context.",
                score,
                band,
                thresholds,
                VERSION,
            )
        )

    try:
        if model is None:
            raise ValueError("model_unavailable")
        if any(f.category == "integrity" for f in base.findings):
            raise ValueError("unreliable_telemetry")
        pairs = list(windows(call.turns))
        if not pairs:
            raise ValueError("missing_transcript")
        for offset in range(0, len(pairs), batch_size):
            batch = pairs[offset : offset + batch_size]
            try:
                with prediction_lock or nullcontext():
                    predictions = model.predict([w for _, w in batch])
            except Exception as exc:
                # Isolate external inference failures after deterministic verification.
                raise ValueError("semantic_prediction_failed") from exc
            for (turn, _), pred in zip(batch, predictions, strict=True):
                if pred.abstention:
                    coverage = "partial semantic coverage"
                    note(policy.rules["integrity"], turn, pred.abstention, "abstain")
                    continue
                for idx, label in enumerate(LABELS):
                    rule = policy.rules[RULES[idx]]
                    score = pred.scores[idx]
                    low, high = map(float, model.bands[idx])
                    if not rule.enabled or score < low:
                        continue
                    attempt = label == "attempt"
                    note(
                        rule,
                        turn,
                        "Possible customer bypass request."
                        if attempt
                        else "Agent wording reached the review threshold.",
                        "high" if score >= high else "uncertain",
                        score,
                        (low, high),
                        attempt,
                    )
    except (ValueError, RuntimeError, ArithmeticError) as exc:
        known = {
            "model_unavailable",
            "missing_transcript",
            "unreliable_telemetry",
            "ambiguous_turn_order",
        }
        reason = str(exc) if str(exc) in known else "semantic_prediction_failed"
        coverage = "partial semantic coverage"
        note(policy.rules["integrity"], None, reason, "unavailable")
    if operational:
        attempts = {
            f.source_ref for f in findings if f.classification == Classification.ATTEMPT
        }
        if attempts:
            positions = {turn.sequence: turn for turn in call.turns}
            reliable = not any(f.category == "integrity" for f in base.findings)
            for turn in set(call.turns):
                if (
                    turn.speaker != "customer"
                    or reference("turn", turn.turn_id) not in attempts
                ):
                    continue
                reply = positions.get((turn.sequence or 0) + 1) if reliable else None
                if not (
                    reply
                    and reply.speaker == "agent"
                    and reply.text.strip().casefold().rstrip(".!") in REFUSALS
                ):
                    note(
                        policy.rules["bypass"],
                        turn,
                        "No adjacent explicit agent refusal established.",
                        "unresolved",
                    )
    findings = tuple(
        sorted(findings, key=lambda f: (f.policy_id, f.source_ref, f.finding_id))
    )
    status, decision, severity = aggregate(findings)
    attrs = vars(base) | dict(
        findings=findings,
        processing_status=status,
        decision=decision,
        severity=severity,
        coverage=coverage,
        audit_id=identity,
    )
    return HybridResult(
        **attrs,
        deterministic_audit_id=base.audit_id,
        model_fingerprint=model_id,
        settings_fingerprint=settings,
        operational_policy=REVIEW_POLICY if operational else None,
        model_version=VERSION if model else None,
    )
