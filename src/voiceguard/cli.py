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
    commands = parser.add_subparsers(dest="command")
    for name in ("generate-data", "train", "evaluate"):
        commands.add_parser(name)
    audit = commands.add_parser(
        "audit", help="Audit JSONL records against deterministic demonstration rules."
    )
    audit.add_argument("--input", required=True, type=Path)
    audit.add_argument("--policy", required=True, type=Path)
    audit.add_argument(
        "--mode", choices=("deterministic", "hybrid"), default="deterministic"
    )
    audit.add_argument("--output", type=Path, help="Write JSONL to a new file.")
    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        return 0
    counts = Counter()
    try:
        if args.command in ("generate-data", "train", "evaluate"):
            from .experiment import execute

            print(json.dumps(execute(args.command), allow_nan=False))
            return 0
        policy = load_policy(args.policy)
        options = {}
        if args.mode == "hybrid":
            from functools import partial

            from .experiment import selected_model
            from .hybrid import audit_hybrid

            try:
                detector = selected_model()
            except (ValueError, OSError):
                detector = None
                print(
                    "Semantic model unavailable. Run train in the repository root.",
                    file=sys.stderr,
                )
            options = dict(
                evaluator=partial(audit_hybrid, model=detector),
                error_coverage="unprocessable; semantic analysis unavailable",
            )
        with ExitStack() as stack:
            source = stack.enter_context(args.input.open("rb"))
            sink = (
                stack.enter_context(args.output.open("x", encoding="utf-8"))
                if args.output
                else sys.stdout
            )
            for result in audit_stream(source, policy, **options):
                print(json.dumps(result, allow_nan=False), file=sink)
                counts[str(result["decision"] or "ERROR")] += 1
    except Invalid as exc:
        print(f"Invalid policy ({exc}).", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"Audit I/O failed ({type(exc).__name__}).", file=sys.stderr)
        return 1
    except ValueError:
        print("Invalid dataset or incompatible model artifact.", file=sys.stderr)
        return 2
    print(
        f"Processed {counts.total()} records. {dict(sorted(counts.items()))}",
        file=sys.stderr,
    )
    return 0
