"""Bounded record framing and independent result serialization."""

from collections.abc import Iterator
from dataclasses import asdict
from typing import BinaryIO

from .domain import Result, Status
from .engine import audit_call
from .policy import Policy
from .validation import Invalid, parse_call


def audit_stream(stream: BinaryIO, policy: Policy) -> Iterator[dict]:
    limit = policy.limits.line_bytes
    line = 0
    while chunk := stream.readline(limit + 1):
        line += 1
        try:
            if len(chunk) > limit:
                while chunk and not chunk.endswith(b"\n"):
                    chunk = stream.readline(limit + 1)
                raise Invalid("line_too_large")
            result = audit_call(parse_call(chunk, policy.limits), policy)
        except Invalid as exc:
            result = Result(
                None,
                None,
                Status.ERROR,
                None,
                None,
                (),
                str(exc),
                policy_version=policy.version,
                policy_fingerprint=policy.fingerprint,
            )
        yield {"source_line": line, **asdict(result)}
