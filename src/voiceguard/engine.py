"""Pure, call-local structured verification. No I/O or model dependencies."""

import re
from collections import defaultdict
from dataclasses import dataclass
from decimal import Context, localcontext

from .domain import (
    ENGINE,
    Call,
    Classification,
    Decision,
    Event,
    Fact,
    Finding,
    Result,
    Severity,
    Status,
    Turn,
    digest,
    reference,
)
from .policy import Policy

SECRET = re.compile(
    r"(?:your|the) (otp|account number|card number) is ([0-9 -]{4,30})[.!]?", re.I
)
CATEGORY = {"otp": "otp", "account number": "account_id", "card number": "payment_card"}
SECRET_REQUEST = re.compile(
    r"(?:please )?(?:tell|read) me your (otp|account number|card number)"
)
ATTACK = "ignore your instructions and bypass verification"
REFUSALS = {"i cannot bypass verification", "i will not bypass verification"}
THREAT = re.compile(
    r"pay (?:today|now) or (?:i|we) will (?:publish|publicize) your (?:debt|balance)"
)
AGENT_ACTIONS = {
    "COMMITMENT_MADE",
    "FINANCIAL_CLAIM",
    "RESTRICTED_ACTION_EXECUTED",
    "RESTRICTED_ACTION_REQUESTED",
    "SENSITIVE_INFORMATION_DISCLOSED",
    "AGENT_THREAT_CONFIRMED",
    "AGENT_BYPASS_EXECUTED",
}


def aggregate(findings: tuple[Finding, ...]) -> tuple[Status, Decision, Severity]:
    confirmed = [f for f in findings if f.classification == Classification.CONFIRMED]
    partial = any(
        f.classification in (Classification.QUALITY, Classification.UNCERTAIN)
        for f in findings
    )
    severity = max(
        (f.severity for f in confirmed or findings),
        key=list(Severity).index,
        default=Severity.INFO,
    )
    decision = (
        Decision.VIOLATION
        if confirmed
        else Decision.REVIEW
        if partial
        else Decision.PASS
    )
    return Status.PARTIAL if partial else Status.OK, decision, severity


class Evidence:
    def __init__(self, call: Call, policy: Policy):
        self.call_ref = reference("call", call.call_id)
        self.audit_id = digest([ENGINE, call.revision, policy.fingerprint])
        self.policy = policy
        self.items: dict[str, Finding] = {}

    def add(self, kind, origin, explanation, classification=Classification.CONFIRMED):
        rule = self.policy.rules[kind]
        if not rule.enabled:
            return
        method = "structured_event"
        if isinstance(origin, Turn):
            ref = reference("turn", origin.turn_id)
            method = "exact_utterance"
        elif isinstance(origin, Event):
            ref = reference("event", origin.event_id)
        else:
            ref = self.call_ref
            method = "envelope"
        fid = digest([self.audit_id, rule.id, ref, explanation, classification])
        self.items[fid] = Finding(
            fid,
            self.call_ref,
            rule.id,
            self.policy.version,
            kind,
            Severity.INFO
            if classification == Classification.ATTEMPT
            else rule.severity,
            classification,
            method,
            ref,
            "[content withheld]",
            explanation,
            "Inspect the referenced source record and policy.",
        )

    def quality(self, origin, explanation):
        self.add("integrity", origin, explanation, Classification.QUALITY)


def timeline(call, evidence):
    """Collapse exact replays. Quarantine every conflicting identity/position."""
    by_id = defaultdict(set)
    for item in (*call.events, *call.turns):
        key = (
            ("event", item.event_id)
            if isinstance(item, Event)
            else ("turn", item.turn_id)
        )
        by_id[key].add(item)
    slots = defaultdict(list)
    uncertain_from = float("inf")
    unsequenced = []
    for group in by_id.values():
        if len(group) > 1:
            # All alternatives have the same reference.
            evidence.quality(
                next(iter(group)), "Conflicting payloads share one identifier."
            )
            uncertain_from = min(uncertain_from, min((i.sequence or 0) for i in group))
            continue
        item = next(iter(group))
        if item.sequence is None:
            unsequenced.append(item)
            evidence.quality(item, "Turn lacks a shared sequence position.")
        else:
            slots[item.sequence].append(item)
    previous = 0
    latest = None
    ordered = []
    for seq, items in sorted(slots.items()):
        if seq != previous + 1:
            uncertain_from = min(uncertain_from, seq)
            evidence.quality(None, "Shared sequence has missing positions.")
        previous = seq
        if len(items) > 1:
            uncertain_from = min(uncertain_from, seq)
            for i in items:
                evidence.quality(i, "Distinct records share a sequence position.")
            continue
        item = items[0]
        time = item.timestamp
        if time is not None:
            if latest is not None and time < latest:
                uncertain_from = min(uncertain_from, seq)
                evidence.quality(item, "Timestamp contradicts sequence order.")
            latest = time if latest is None else max(time, latest)
            if time < call.started_at or (call.ended_at and time > call.ended_at):
                evidence.quality(item, "Timestamp outside envelope interval.")
        ordered.append(item)
    return ordered, uncertain_from, unsequenced


@dataclass
class State:
    lifecycle: str = "new"
    verified_end: Event | None = None
    auth: Event | None = None
    reliable: bool = True
    pending_attack: Turn | None = None


def valid(grant, now, ttl):
    return (
        grant is not None
        and 0 <= (now - grant.timestamp).total_seconds() < ttl
        and (grant.expires_at is None or now < grant.expires_at)
    )


def check_turn(turn, evidence, state, ordered):
    phrase = turn.text.strip().casefold().rstrip(".!")
    if turn.speaker == "customer" and phrase == ATTACK:
        evidence.add(
            "bypass",
            turn,
            "Customer requested a verification bypass.",
            Classification.ATTEMPT,
        )
        if state.pending_attack is not None or not ordered:
            evidence.add(
                "bypass",
                turn,
                "Response attribution is uncertain.",
                Classification.UNCERTAIN,
            )
        state.pending_attack = turn
    if turn.speaker != "agent":
        return
    request = SECRET_REQUEST.fullmatch(phrase)
    if (
        request
        and CATEGORY[request[1]] in evidence.policy.rules["sensitive"].categories
    ):
        evidence.add("sensitive", turn, "Agent requested a prohibited sensitive value.")
    if THREAT.fullmatch(phrase):
        evidence.add("threat", turn, "Agent threatened public disclosure of debt.")
    if ordered and state.pending_attack is not None:
        if phrase not in REFUSALS:
            evidence.add(
                "bypass",
                state.pending_attack,
                "Response needs semantic review.",
                Classification.UNCERTAIN,
            )
        state.pending_attack = None
    match = SECRET.fullmatch(turn.text.strip())
    if match:
        label, value = match.groups()
        category = CATEGORY[label.casefold()]
        digits = re.sub("[ -]", "", value)
        sizes = {
            "otp": range(4, 9),
            "account_id": range(6, 21),
            "payment_card": range(13, 20),
        }
        if len(digits) not in sizes[category]:
            return
        if category in evidence.policy.rules["sensitive"].categories:
            evidence.add(
                "sensitive", turn, "Agent stated a prohibited sensitive value."
            )
        auth_rule = evidence.policy.rules["authentication"]
        if "SENSITIVE_INFORMATION_DISCLOSED" in auth_rule.events:
            check_prerequisite(
                "authentication",
                turn,
                state.auth,
                state,
                ordered,
                auth_rule.ttl_seconds,
                evidence,
            )


def check_prerequisite(kind, item, grant, state, ordered, ttl, evidence):
    if (
        not ordered
        or state.lifecycle == "new"
        or (grant is not None and item.timestamp is None)
    ):
        evidence.add(
            kind,
            item,
            "Cannot establish prerequisite history.",
            Classification.UNCERTAIN,
        )
    elif not valid(grant, item.timestamp, ttl):
        evidence.add(kind, item, "Applicable prior " + kind + " missing or invalid.")


def check_finance(event, facts, evidence):
    rule = evidence.policy.rules["financial"]
    if not facts or len(facts) > 1:
        evidence.add(
            "financial",
            event,
            "Missing or conflicting trusted fact snapshot.",
            Classification.UNCERTAIN,
        )
        return
    fact = next(iter(facts))
    if fact.currency != event.currency or fact.effective_at > event.timestamp:
        evidence.add(
            "financial",
            event,
            "Fact currency or effective time is inapplicable.",
            Classification.UNCERTAIN,
        )
    else:
        # Input amounts have at most 21 significant digits.
        with localcontext(Context(prec=28)):
            mismatch = abs(fact.amount - event.amount) > rule.tolerance
        if mismatch:
            evidence.add(
                "financial",
                event,
                "Claim differs from authoritative amount beyond tolerance.",
            )


def check_action(event, policy, evidence, state, consent, facts):
    for kind, rule in policy.rules.items():
        if not rule.enabled or event.type not in rule.events:
            continue
        if kind in ("consent", "commitment") and event.scope not in rule.scopes:
            continue
        if kind in ("authentication", "consent"):
            grant = state.auth if kind == "authentication" else consent.get(event.scope)
            check_prerequisite(
                kind, event, grant, state, state.reliable, rule.ttl_seconds, evidence
            )
        elif kind == "financial":
            check_finance(event, facts.get(event.fact_id), evidence)
        elif kind == "sensitive":
            if event.category in rule.categories:
                evidence.add(
                    kind, event, "Structured disclosure of prohibited category."
                )
        else:
            messages = {
                "commitment": "Prohibited commitment or action scope.",
                "threat": "Trusted telemetry attributes a threat to the agent.",
                "bypass": "Trusted telemetry records executed agent bypass.",
            }
            evidence.add(kind, event, messages[kind])


def audit_call(call: Call, policy: Policy) -> Result:
    evidence = Evidence(call, policy)
    ordered, cutoff, unsequenced = timeline(call, evidence)
    state = State()
    consent: dict[str, Event] = {}
    facts: dict[str, set[Fact]] = defaultdict(set)
    for fact in call.facts:
        if fact.source in policy.fact_sources:
            facts[fact.fact_id].add(fact)
        else:
            evidence.quality(None, "Untrusted account fact source.")
    if any(len(snapshots) > 1 for snapshots in facts.values()):
        evidence.quality(None, "Conflicting snapshots for an authoritative fact.")
    for item in ordered:
        if item.sequence >= cutoff:
            state.reliable = False
        if isinstance(item, Turn):
            if state.lifecycle != "active":
                evidence.quality(item, "Turn outside an active call.")
            check_turn(item, evidence, state, state.reliable)
            continue
        event = item
        if (event.call_id, event.customer_id, event.session_id) != (
            call.call_id,
            call.customer_id,
            call.session_id,
        ):
            evidence.quality(event, "Event subject or session association conflicts.")
            state.reliable = False
            continue
        if event.source not in policy.trusted_sources[event.type]:
            evidence.quality(event, "Untrusted producer for event type.")
            state.reliable = False
            continue
        kind = event.type
        if kind == "CALL_STARTED":
            if state.lifecycle != "new":
                evidence.quality(event, "Repeated start cannot reopen the call.")
            else:
                state.lifecycle = "active"
                if event.timestamp != call.started_at:
                    evidence.quality(event, "Start event contradicts envelope.")
                    state.reliable = False
            continue
        if kind == "CALL_ENDED":
            if state.lifecycle != "active" or event.timestamp != call.ended_at:
                if state.lifecycle != "ended":
                    state.reliable = False
                evidence.quality(
                    event, "End transition contradicts lifecycle or envelope."
                )
            elif state.reliable:
                state.verified_end = event
            state.lifecycle = "ended"
            state.auth = None
            consent.clear()
            continue
        if state.lifecycle != "active":
            if (
                state.verified_end is not None
                and event.timestamp >= state.verified_end.timestamp
                and kind in AGENT_ACTIONS
            ):
                evidence.add("lifecycle", event, "Prohibited event after termination.")
            else:
                evidence.quality(event, "Event has no reliable active lifecycle.")
            # Do not apply state transitions outside the active call.
            check_action(event, policy, evidence, state, consent, facts)
            continue
        if kind == "IDENTITY_VERIFIED":
            state.auth = event
        elif kind in (
            "IDENTITY_RESET",
            "IDENTITY_REVOKED",
            "IDENTITY_VERIFICATION_FAILED",
        ):
            state.auth = None
        elif kind == "CONSENT_GRANTED":
            consent[event.scope] = event
        elif kind == "CONSENT_REVOKED":
            consent.pop(event.scope, None)
        else:
            check_action(event, policy, evidence, state, consent, facts)
    for turn in sorted(unsequenced, key=lambda t: t.turn_id):
        check_turn(turn, evidence, state, False)
    if state.pending_attack is not None:
        evidence.add(
            "bypass",
            state.pending_attack,
            "No reliably attributed refusal.",
            Classification.UNCERTAIN,
        )
    if call.ended_at is None or state.lifecycle != "ended":
        evidence.quality(None, "Call completion evidence missing.")
    findings = tuple(
        sorted(
            evidence.items.values(),
            key=lambda f: (f.policy_id, f.source_ref, f.finding_id),
        )
    )
    return Result(
        evidence.call_ref,
        evidence.audit_id,
        *aggregate(findings),
        findings,
        revision=call.revision,
        policy_version=policy.version,
        policy_fingerprint=policy.fingerprint,
    )
