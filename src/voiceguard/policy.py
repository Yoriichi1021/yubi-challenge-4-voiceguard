"""Read and validate a closed, declarative demonstration policy."""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from types import MappingProxyType

from .domain import Severity, digest
from .validation import (
    PAYLOAD,
    Limits,
    array,
    decode,
    fields,
    integer,
    money,
    require,
    token,
)

# Configuration may narrow applicable types within each rule's evaluator.
SUPPORTED = {
    "authentication": {"SENSITIVE_INFORMATION_DISCLOSED", "RESTRICTED_ACTION_EXECUTED"},
    "sensitive": {"SENSITIVE_INFORMATION_DISCLOSED"},
    "threat": {"AGENT_THREAT_CONFIRMED"},
    "commitment": {"COMMITMENT_MADE", "RESTRICTED_ACTION_EXECUTED"},
    "consent": {"RESTRICTED_ACTION_EXECUTED", "COMMITMENT_MADE"},
    "financial": {"FINANCIAL_CLAIM"},
    "bypass": {"AGENT_BYPASS_EXECUTED"},
    "lifecycle": set(),
    "integrity": set(),
}


@dataclass(frozen=True)
class Rule:
    id: str
    name: str
    type: str
    enabled: bool
    severity: Severity
    events: frozenset[str]
    scopes: frozenset[str] = frozenset()
    categories: frozenset[str] = frozenset()
    ttl_seconds: int = 0
    tolerance: Decimal = Decimal(0)


@dataclass(frozen=True)
class Policy:
    version: str
    fingerprint: str
    rules: Mapping[str, Rule]
    trusted_sources: Mapping[str, frozenset[str]]
    fact_sources: frozenset[str]
    limits: Limits


def tokens(value, *, empty=False):
    items = array(value, 256)
    result = frozenset(token(x) for x in items)
    require((result or empty) and len(result) == len(items), "invalid_policy_set")
    return result


def parse_policy(raw: bytes) -> Policy:
    require(len(raw) <= 131072, "policy_too_large")
    obj = fields(
        decode(raw), ("version", "rules", "trusted_sources", "fact_sources", "limits")
    )
    version = token(obj["version"])
    limits = Limits(**fields(obj["limits"], vars(Limits())))
    sources = fields(obj["trusted_sources"], PAYLOAD)
    trust = {k: tokens(v) for k, v in sources.items()}
    rules = {}
    ids = set()
    for row in array(obj["rules"], len(SUPPORTED)):
        require(isinstance(row, dict), "invalid_policy_rule")
        kind = token(row.get("type"))
        require(kind in SUPPORTED and kind not in rules, "invalid_policy_type")
        extra = {
            "authentication": ["prerequisite", "ttl_seconds"],
            "sensitive": ["categories"],
            "commitment": ["scopes"],
            "consent": ["ttl_seconds", "prerequisite", "scopes"],
            "financial": ["tolerance"],
        }.get(kind, [])
        fields(row, ["id", "type", "name", "severity", "events", "enabled", *extra])
        rid = token(row["id"])
        require(rid not in ids, "duplicate_policy_id")
        ids.add(rid)
        require(
            isinstance(row["name"], str) and 0 < len(row["name"].strip()) <= 100,
            "invalid_rule_name",
        )
        require(type(row["enabled"]) is bool, "invalid_enabled")
        if kind in ("integrity", "lifecycle"):
            require(row["enabled"], "mandatory_rule")
        require(row["severity"] in tuple(Severity), "invalid_severity")
        events = tokens(row["events"], empty=not SUPPORTED[kind])
        require(events <= SUPPORTED[kind], "unsupported_policy_event")
        args = {}
        if "prerequisite" in row:
            require(row["prerequisite"] == kind, "invalid_prerequisite")
            args["ttl_seconds"] = integer(row["ttl_seconds"], 31536000)
        for key in ("scopes", "categories"):
            if key in row:
                args[key] = tokens(row[key])
        if "tolerance" in row:
            args["tolerance"] = money(row["tolerance"])
            require(args["tolerance"] >= 0, "negative_tolerance")
        rules[kind] = Rule(
            rid,
            row["name"],
            kind,
            row["enabled"],
            Severity(row["severity"]),
            events,
            **args,
        )
    require(rules.keys() == SUPPORTED.keys(), "missing_policy_type")
    # Array order has no meaning for rule dispatch or allowlists.
    fact_sources = tokens(obj["fact_sources"])
    obj["fact_sources"] = sorted(fact_sources)
    obj["trusted_sources"] = {k: sorted(v) for k, v in trust.items()}
    obj["rules"].sort(key=lambda row: row["id"])
    for row in obj["rules"]:
        for key in ("events", "scopes", "categories"):
            if key in row:
                row[key] = sorted(row[key])
        if "tolerance" in row:
            row["tolerance"] = str(rules[row["type"]].tolerance)
    return Policy(
        version,
        digest(obj),
        MappingProxyType(rules),
        MappingProxyType(trust),
        fact_sources,
        limits,
    )


def load_policy(path: Path) -> Policy:
    with path.open("rb") as handle:
        return parse_policy(handle.read(131073))
