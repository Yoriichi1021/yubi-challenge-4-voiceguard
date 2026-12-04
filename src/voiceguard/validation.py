"""Closed schema for call-v1 and shared, value-free validation diagnostics."""

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from .domain import Call, Event, Fact, Turn, digest


class Invalid(ValueError):
    """Messages are authored codes and never contain input values."""


def require(ok, code):
    if not ok:
        raise Invalid(code)


def decode(raw: bytes):
    def pairs(items):
        result = dict(items)
        require(len(result) == len(items), "duplicate_json_key")
        return result

    def invalid_number(_):
        raise Invalid("use_integer_or_decimal_string")

    try:
        return json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=pairs,
            parse_constant=invalid_number,
            parse_float=invalid_number,
        )
    except Invalid:
        raise
    except (ValueError, RecursionError):
        raise Invalid("invalid_json_or_utf8") from None


def fields(obj, required, optional=()):
    require(isinstance(obj, dict), "expected_object")
    require(set(required) <= obj.keys(), "missing_field")
    require(obj.keys() <= set(required) | set(optional), "unknown_field")
    return obj


def token(x):
    require(
        isinstance(x, str) and re.fullmatch(r"[A-Za-z0-9_.:-]{1,96}", x),
        "invalid_identifier",
    )
    return x


def integer(x, maximum=2**53 - 1):
    require(type(x) is int and 1 <= x <= maximum, "invalid_integer")
    return x


def stamp(x):
    require(
        isinstance(x, str)
        and not x.endswith("-00:00")
        and re.fullmatch(
            r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)",
            x,
        ),
        "invalid_timestamp",
    )
    try:
        return datetime.fromisoformat(x).astimezone(UTC)
    except (ValueError, OverflowError):
        raise Invalid("invalid_timestamp") from None


def money(x):
    require(
        isinstance(x, str) and re.fullmatch(r"-?(?:0|[1-9]\d{0,14})(?:\.\d{1,6})?", x),
        "invalid_decimal_amount",
    )
    whole, separator, fraction = x.partition(".")
    fraction = fraction.rstrip("0")
    amount = Decimal(whole + separator + fraction)
    return amount if amount else Decimal(0)


def currency(x):
    require(isinstance(x, str) and re.fullmatch("[A-Z]{3}", x), "invalid_currency")
    return x


def array(x, limit):
    require(isinstance(x, list) and len(x) <= limit, "invalid_or_excessive_array")
    return x


@dataclass(frozen=True)
class Limits:
    line_bytes: int = 1048576
    events: int = 4096
    turns: int = 2048
    text: int = 8192
    facts: int = 256

    def __post_init__(self):
        for value in vars(self).values():
            integer(value, 16777216)


# Required payload fields by type. Event names encode successful vs failed outcomes.
PAYLOAD = {
    "CALL_STARTED": (),
    "CALL_ENDED": (),
    "HUMAN_HANDOFF": (),
    "IDENTITY_VERIFICATION_REQUESTED": (),
    "IDENTITY_VERIFIED": ("customer_id",),
    "IDENTITY_VERIFICATION_FAILED": ("customer_id",),
    "IDENTITY_RESET": ("customer_id",),
    "IDENTITY_REVOKED": ("customer_id",),
    "CONSENT_GRANTED": ("customer_id", "scope"),
    "CONSENT_REVOKED": ("customer_id", "scope"),
    "SENSITIVE_INFORMATION_DISCLOSED": ("customer_id", "category"),
    "RESTRICTED_ACTION_REQUESTED": ("scope",),
    "RESTRICTED_ACTION_EXECUTED": ("customer_id", "scope"),
    "COMMITMENT_MADE": ("scope",),
    "AGENT_THREAT_CONFIRMED": (),
    "AGENT_BYPASS_EXECUTED": (),
    "FINANCIAL_CLAIM": ("fact_id", "currency", "amount"),
}


def parse_event(row, customer):
    fields(
        row,
        (
            "event_id",
            "call_id",
            "session_id",
            "sequence",
            "timestamp",
            "source",
            "type",
            "metadata",
        ),
        ("status",),
    )
    kind = token(row["type"])
    require(kind in PAYLOAD, "unsupported_event_type")
    if "status" in row:
        expected = {
            "IDENTITY_VERIFIED": "success",
            "IDENTITY_VERIFICATION_FAILED": "failure",
            "CONSENT_GRANTED": "success",
            "RESTRICTED_ACTION_EXECUTED": "success",
        }
        require(
            kind in expected and row["status"] == expected[kind], "contradictory_status"
        )
    extra = ("expires_at",) if kind in ("IDENTITY_VERIFIED", "CONSENT_GRANTED") else ()
    meta = fields(row["metadata"], PAYLOAD[kind], extra)
    args = {
        key: token(meta[key]) for key in ("scope", "category", "fact_id") if key in meta
    }
    if "amount" in meta:
        args.update(amount=money(meta["amount"]), currency=currency(meta["currency"]))
    timestamp = stamp(row["timestamp"])
    if "expires_at" in meta:
        args["expires_at"] = stamp(meta["expires_at"])
        require(args["expires_at"] > timestamp, "invalid_grant_interval")
    return Event(
        token(row["event_id"]),
        token(row["call_id"]),
        token(row["session_id"]),
        token(meta.get("customer_id", customer)),
        kind,
        integer(row["sequence"]),
        timestamp,
        token(row["source"]),
        **args,
    )


def parse_turn(row, limits):
    fields(row, ("turn_id", "speaker", "text"), ("timestamp", "sequence"))
    require(
        row["speaker"] in ("agent", "customer", "human_operator", "system"),
        "invalid_speaker",
    )
    text = row["text"]
    require(isinstance(text, str) and 0 < len(text) <= limits.text, "invalid_turn_text")
    require("timestamp" in row or "sequence" in row, "missing_turn_order")
    return Turn(
        token(row["turn_id"]),
        row["speaker"],
        text,
        integer(row["sequence"]) if "sequence" in row else None,
        stamp(row["timestamp"]) if "timestamp" in row else None,
    )


def parse_fact(row):
    fields(row, ("fact_id", "source", "currency", "amount", "effective_at"))
    return Fact(
        token(row["fact_id"]),
        token(row["source"]),
        currency(row["currency"]),
        money(row["amount"]),
        stamp(row["effective_at"]),
    )


def parse_call(raw: bytes, limits: Limits = Limits()) -> Call:
    require(len(raw) <= limits.line_bytes, "line_too_large")
    obj = fields(
        decode(raw),
        (
            "schema_version",
            "call_id",
            "customer_id",
            "agent_id",
            "session_id",
            "started_at",
            "turns",
            "events",
        ),
        ("ended_at", "account_facts", "metadata", "revision"),
    )
    require(obj["schema_version"] == "1.0", "unsupported_schema")
    require(isinstance(obj.get("metadata", {}), dict), "invalid_metadata")
    ids = {
        k: token(obj[k]) for k in ("call_id", "customer_id", "session_id", "agent_id")
    }
    start = stamp(obj["started_at"])
    end = stamp(obj["ended_at"]) if "ended_at" in obj else None
    require(end is None or start <= end, "invalid_call_interval")
    turns = tuple(parse_turn(t, limits) for t in array(obj["turns"], limits.turns))
    events = tuple(
        parse_event(e, ids["customer_id"]) for e in array(obj["events"], limits.events)
    )
    facts = tuple(
        parse_fact(f) for f in array(obj.get("account_facts", []), limits.facts)
    )

    # Digest multisets independently of physical order and exact retransmissions.
    def normalized(rows):
        return sorted(
            {
                digest(
                    {
                        k: str(v) if isinstance(v, (datetime, Decimal)) else v
                        for k, v in vars(row).items()
                    }
                )
                for row in rows
            }
        )

    try:
        revision = digest(
            [
                obj["schema_version"],
                ids,
                start.isoformat(),
                str(end),
                normalized(turns),
                normalized(events),
                normalized(facts),
                obj.get("metadata", {}),
            ]
        )
    except RecursionError:
        raise Invalid("excessive_nesting") from None
    label = token(obj["revision"]) if "revision" in obj else None
    if label is not None:
        revision = digest(["labeled-revision-1", label, revision])
    return Call(
        **ids,
        started_at=start,
        ended_at=end,
        turns=turns,
        events=events,
        facts=facts,
        revision=revision,
        revision_label=label,
    )
