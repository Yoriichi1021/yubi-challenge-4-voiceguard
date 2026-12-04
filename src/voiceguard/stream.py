"""Bounded record framing and independent, redacted per-record evaluation."""

from collections.abc import Iterator
from dataclasses import asdict, dataclass
from typing import BinaryIO

from .domain import Result, Status, reference
from .engine import audit_call
from .policy import Policy
from .validation import Invalid, parse_call


def frames(stream: BinaryIO, limit: int) -> Iterator[bytes | None]:
    """One item per physical line. Drain oversized lines in bounded chunks."""
    while chunk := stream.readline(limit + 1):
        if len(chunk) <= limit:
            yield chunk
        else:
            while chunk and not chunk.endswith(b"\n"):
                chunk = stream.readline(limit + 1)
            yield None


@dataclass(frozen=True)
class Assessment:
    result: Result
    outcome: str
    label_ref: str | None = None


def assess(raw, policy, evaluator=audit_call, error_coverage=None) -> Assessment:
    def error(code, call=None):
        return Result(
            reference("call", call.call_id) if call else None,
            None,
            Status.ERROR,
            None,
            None,
            (),
            code,
            revision=call.revision if call else None,
            policy_version=policy.version,
            policy_fingerprint=policy.fingerprint,
            **({"coverage": error_coverage} if error_coverage else {}),
        )

    try:
        if raw is None:
            raise Invalid("line_too_large")
        call = parse_call(raw, policy.limits)
    except Invalid as exc:
        return Assessment(error(str(exc)), "invalid")
    label = reference("revision", call.revision_label) if call.revision_label else None
    try:
        result = evaluator(call, policy)
    except Exception:
        # Per-call evaluator boundary. Never emit exception text or a safe decision.
        return Assessment(error("worker_failed", call), "worker_error", label)
    failed = any(
        f.explanation in {"model_unavailable", "semantic_prediction_failed"}
        for f in result.findings
    )
    return Assessment(result, "semantic_error" if failed else "audited", label)


def audit_stream(
    stream: BinaryIO, policy: Policy, evaluator=audit_call, *, error_coverage=None
) -> Iterator[dict]:
    for line, raw in enumerate(frames(stream, policy.limits.line_bytes), 1):
        item = assess(raw, policy, evaluator, error_coverage)
        yield {"source_line": line, **asdict(item.result)}
