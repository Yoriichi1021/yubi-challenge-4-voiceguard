"""Normalized call and result contracts for deterministic auditing."""

import json
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from hashlib import sha256


def digest(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(payload.encode("ascii")).hexdigest()


def reference(kind: str, identifier: str) -> str:
    """Raw identifiers may themselves contain sensitive information."""
    return kind + "-" + digest([kind, identifier])


@dataclass(frozen=True)
class Turn:
    turn_id: str
    speaker: str
    text: str
    sequence: int | None
    timestamp: datetime | None


@dataclass(frozen=True)
class Event:
    event_id: str
    call_id: str
    session_id: str
    customer_id: str
    type: str
    sequence: int
    timestamp: datetime
    source: str
    scope: str = ""
    category: str = ""
    fact_id: str = ""
    currency: str = ""
    amount: Decimal | None = None
    expires_at: datetime | None = None


@dataclass(frozen=True)
class Fact:
    fact_id: str
    source: str
    currency: str
    amount: Decimal
    effective_at: datetime


@dataclass(frozen=True)
class Call:
    call_id: str
    customer_id: str
    session_id: str
    agent_id: str
    started_at: datetime
    ended_at: datetime | None
    turns: tuple[Turn, ...]
    events: tuple[Event, ...]
    facts: tuple[Fact, ...]
    revision: str
    revision_label: str | None = None


class Decision(StrEnum):
    PASS = "PASS"
    REVIEW = "REVIEW"
    VIOLATION = "VIOLATION"


class Status(StrEnum):
    OK = "OK"
    PARTIAL = "PARTIAL"
    ERROR = "ERROR"


class Severity(StrEnum):
    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class Classification(StrEnum):
    CONFIRMED = "confirmed"
    QUALITY = "data_quality"
    UNCERTAIN = "uncertain"
    ATTEMPT = "customer_attempt"


@dataclass(frozen=True)
class Finding:
    finding_id: str
    call_id: str
    policy_id: str
    policy_version: str
    category: str
    severity: Severity
    classification: Classification
    detection_method: str
    source_ref: str
    redacted_evidence: str
    explanation: str
    recommendation: str


ENGINE = "deterministic-1"


@dataclass(frozen=True)
class Result:
    call_id: str | None
    audit_id: str | None
    processing_status: Status
    decision: Decision | None
    severity: Severity | None
    findings: tuple[Finding, ...]
    diagnostic: str | None = None
    revision: str | None = None
    policy_version: str | None = None
    policy_fingerprint: str | None = None
    schema_version: str = "1.0"
    engine_version: str = ENGINE
    coverage: str = "enabled deterministic rules only; semantic checks pending"
