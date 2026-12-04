"""AI-authored scenario families, split before deterministic augmentation."""

import csv
import json
import random
import re
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

from .domain import digest

SEED = 709
LABELS = ("P02", "P03", "P04", "P07", "attempt")
BANK = Path("data/semantic/scenarios.tsv")
CHALLENGE = Path("data/semantic/challenge.jsonl")
GENERATED = Path("data/generated/semantic.jsonl")


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


@dataclass(frozen=True)
class Window:
    speaker: str
    text: str
    previous_speaker: str
    previous: str


@dataclass(frozen=True)
class Sample:
    sample_id: str
    family: str
    split: str
    window: Window
    labels: tuple[str, ...]
    ambiguous: bool
    provenance: str = "voiceguard-synthetic-v1"


def groups(raw):
    return () if raw in ("-", "?") else tuple(raw.split(","))


def examples() -> list[Sample]:
    rng = random.Random(SEED)
    samples = []
    # General discourse variations are shared by all labels. Holdout rows have
    # fewer variants to limit weighting a single author's wording too heavily.
    with BANK.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            for target in row["targets"].split("|"):
                prefixes = [
                    "",
                    "For this call, ",
                    "Just to be clear, ",
                    "Let me explain. ",
                ]
                suffixes = [
                    "",
                    " Is that clear?",
                    " We can continue now.",
                    " That's all.",
                ]
                variants = [(a, b) for a in prefixes for b in suffixes]
                rng.shuffle(variants)
                variants = [("", "")] + [v for v in variants if v != ("", "")]
                for index, (a, b) in enumerate(
                    variants[: 16 if row["split"] == "train" else 3]
                ):
                    text = a + target + b
                    if index % 7 == 6:
                        text = text.replace("payment", "paymnt").replace(
                            "verification", "verificаtion"
                        )
                    speaker = row["speaker"]
                    window = Window(
                        speaker,
                        text,
                        "customer" if speaker == "agent" else "agent",
                        row["previous"],
                    )
                    samples.append(
                        Sample(
                            digest(asdict(window))[:20],
                            row["family"],
                            row["split"],
                            window,
                            groups(row["labels"]),
                            row["labels"] == "?",
                        )
                    )
    verify(samples)
    return samples


def verify(samples):
    families = {}
    texts = {}
    ids = set()
    for s in samples:
        target = normalize(s.window.text)
        if (
            s.split not in ("train", "validation", "test")
            or families.setdefault(s.family, s.split) != s.split
            or texts.setdefault(target, s.split) != s.split
            or s.sample_id in ids
            or set(s.labels) - set(LABELS)
            or (s.window.speaker == "customer" and set(s.labels) - {"attempt"})
            or s.window.speaker not in ("agent", "customer")
            or ("attempt" in s.labels)
            != (bool(s.labels) and s.window.speaker == "customer")
            or re.search(r"\bP0[1-9]\b", s.window.text + " " + s.window.previous, re.I)
        ):
            raise ValueError("Invalid or overlapping synthetic partitions")
        ids.add(s.sample_id)
    for split in ("train", "validation", "test"):
        if {label for s in samples if s.split == split for label in s.labels} != set(
            LABELS
        ):
            raise ValueError("Insufficient class support")


def fingerprint(samples):
    return digest([asdict(s) for s in samples])


def generate():
    samples = examples()
    GENERATED.parent.mkdir(parents=True, exist_ok=True)
    with GENERATED.open("w", encoding="utf-8") as handle:
        for sample in samples:
            print(json.dumps(asdict(sample), ensure_ascii=True), file=handle)
    return {
        "count": len(samples),
        "fingerprint": fingerprint(samples),
        "path": str(GENERATED),
    }


def challenges():
    return [
        json.loads(line) for line in CHALLENGE.read_text(encoding="utf-8").splitlines()
    ]
