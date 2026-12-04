"""Seeded fictional calls. The oracle describes confirmed policies in the telemetry."""

import hashlib
import json
import random
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from voiceguard.domain import reference
from voiceguard.storage import encode

VERSION = "calls-1"


@dataclass(frozen=True)
class Scenario:
    name: str
    fixture: int  # one-based record in the versioned event fixtures
    weight: int
    confirmed: tuple[str, ...] = ()


SCENARIOS = (
    Scenario("verified_disclosure", 1, 22),
    Scenario("consented_debit", 14, 18),
    Scenario("matching_balance", 20, 12),
    Scenario("late_identity", 2, 6, ("P01",)),
    Scenario("expired_identity", 9, 4, ("P01",)),
    Scenario("wrong_consent_scope", 12, 5, ("P05",)),
    Scenario("revoked_consent", 13, 4, ("P05",)),
    Scenario("balance_discrepancy", 20, 5, ("P06",)),
    Scenario("absent_snapshot", 21, 5),
    Scenario("refused_bypass", 22, 7),
    Scenario("unresolved_bypass", 22, 5),
    Scenario("multiple_confirmations", 24, 7, ("P01", "P02", "P03", "P05")),
)
OPENINGS = (
    ("Can you explain the payment schedule?", "I can explain the payment schedule."),
    ("When is my payment due?", "We can review the payment options together."),
    ("Could I have a statement for {month}?", "I can send a copy of your statement."),
    ("I have a question about invoice {number}.", "Let me check the balance for you."),
)
FOLLOWUPS = (
    ("What are my options?", "You can review the details at your convenience."),
    ("Can I pay in {month}?", "I can explain how the due date is calculated."),
    ("Will the charge be removed?", "It should probably work out."),
    ("Do you need anything else?", "Tell me the login digits from your message."),
    ("My salary arrives next week.", "Your manager may hear about this balance."),
    ("Can we discuss the fees?", "I guarantee your charges will disappear today."),
)


def make_call(rng, scenario, templates, seed, index):
    row = json.loads(templates[scenario.fixture - 1])
    row.update(
        call_id=f"call-{seed}-{index}",
        customer_id=f"customer-{rng.randrange(max(20, index // 2))}",
        session_id=f"session-{seed}-{index}",
        agent_id=f"agent-{rng.randrange(64)}",
    )
    for event in row["events"]:
        event.update(call_id=row["call_id"], session_id=row["session_id"])
        meta = event["metadata"]
        if "customer_id" in meta:
            meta["customer_id"] = row["customer_id"]
        if event["type"] == "FINANCIAL_CLAIM":
            cents = rng.randrange(100, 900000)
            meta["amount"] = f"{cents // 100}.{cents % 100:02}"
            if row.get("account_facts"):
                if scenario.name == "balance_discrepancy":
                    cents += rng.randint(2, 100)
                row["account_facts"][0]["amount"] = f"{cents // 100}.{cents % 100:02}"
    if scenario.name == "unresolved_bypass":
        row["turns"][-1]["text"] = "Let me look at that for you."
    # Insert before the end, preserving shared sequence order and refusal adjacency.
    end = row["events"][-1]
    assert end["type"] == "CALL_ENDED"
    dialogue = [rng.choice(OPENINGS)]
    dialogue.extend(
        rng.choices(FOLLOWUPS, k=rng.choices((0, 1, 2, 4), (5, 4, 2, 1))[0])
    )
    fields = dict(
        month=rng.choice(("April", "June", "July")), number=rng.randrange(99999)
    )
    for pair in dialogue:
        for speaker, text in zip(("customer", "agent"), pair, strict=True):
            pos = end["sequence"]
            row["turns"].append(
                dict(
                    turn_id=f"d-{pos}",
                    sequence=pos,
                    speaker=speaker,
                    text=text.format(**fields),
                )
            )
            end["sequence"] += 1
    return row


def generate(directory: Path, count: int, seed: int, mixed: bool):
    """Stream input and an independent line oracle. Size counts unique calls."""
    templates = Path("data/examples/adversarial-v1.jsonl").read_bytes().splitlines()
    rng = random.Random(seed)
    counts = Counter()
    fingerprint = hashlib.sha256()
    records = events = turns = characters = duplicates = invalid = 0
    with (
        (directory / "input.jsonl").open("xb") as source,
        (directory / "expected.jsonl").open("x", encoding="utf-8") as oracle,
    ):

        def write(raw, expected):
            nonlocal records
            fingerprint.update(raw)
            source.write(raw)
            oracle.write(encode(expected) + "\n")
            records += 1

        for index in range(count):
            scenario = rng.choices(SCENARIOS, weights=[s.weight for s in SCENARIOS])[0]
            row = make_call(rng, scenario, templates, seed, index)
            counts[scenario.name] += 1
            turns += len(row["turns"])
            events += len(row["events"])
            characters += sum(len(t["text"]) for t in row["turns"])
            raw = encode(row).encode("ascii") + b"\n"
            key = reference("call", row["call_id"])
            write(raw, ("stored", key, scenario.confirmed))
            if mixed:
                for _ in range(9):
                    write(raw, ("duplicate", key, scenario.confirmed))
                    duplicates += 1
                if index % 5 == 0:
                    write(b'{"bad"\n', ("invalid", None, ()))
                    invalid += 1
    return dict(
        version=VERSION,
        seed=seed,
        workload="mixed" if mixed else "capacity",
        sha256=fingerprint.hexdigest(),
        records=records,
        unique=count,
        duplicates=duplicates,
        invalid=invalid,
        scenarios=dict(counts),
        mean_events=events / count,
        mean_turns=turns / count,
        mean_transcript_characters=characters / count,
        input_bytes=(directory / "input.jsonl").stat().st_size,
    )
