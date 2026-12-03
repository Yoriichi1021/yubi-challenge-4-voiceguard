"""VoiceGuard module CLI."""

import argparse
import json
import sys
from collections import Counter
from contextlib import ExitStack
from importlib.metadata import version
from pathlib import Path

from .policy import load_policy
from .stream import audit_stream
from .validation import Invalid


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="voiceguard",
        description=(
            "VoiceGuard project foundation for independent voice-agent safety "
            "auditing. Phase 1 package information and deterministic JSONL auditing."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('voiceguard')}"
    )
    audit = parser.add_subparsers(dest="command").add_parser(
        "audit", help="Audit JSONL records against deterministic demonstration rules."
    )
    audit.add_argument("--input", required=True, type=Path)
    audit.add_argument("--policy", required=True, type=Path)
    audit.add_argument("--output", type=Path, help="Write JSONL to a new file.")
    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        return 0
    counts = Counter()
    try:
        policy = load_policy(args.policy)
        with ExitStack() as stack:
            source = stack.enter_context(args.input.open("rb"))
            sink = (
                stack.enter_context(args.output.open("x", encoding="utf-8"))
                if args.output
                else sys.stdout
            )
            for result in audit_stream(source, policy):
                print(json.dumps(result, allow_nan=False), file=sink)
                counts[str(result["decision"] or "ERROR")] += 1
    except Invalid as exc:
        print(f"Invalid policy ({exc}).", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"Audit I/O failed ({type(exc).__name__}).", file=sys.stderr)
        return 1
    print(
        f"Processed {counts.total()} records. {dict(sorted(counts.items()))}",
        file=sys.stderr,
    )
    return 0
