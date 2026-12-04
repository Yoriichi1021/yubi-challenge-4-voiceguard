"""VoiceGuard module CLI."""

import argparse
import json
import sqlite3
import sys
from contextlib import ExitStack
from importlib.metadata import version
from pathlib import Path

from . import storage
from .pipeline import Options, run_pipeline
from .policy import load_policy
from .validation import Invalid


def check_paths(database, *paths):
    paths = [path.resolve() for path in paths if path and path != Path("-")]
    if database:
        base = database.resolve()
        if database.suffix.lower() not in (".sqlite", ".sqlite3", ".db"):
            raise ValueError("database path requires .sqlite, .sqlite3 or .db")
        if base.exists() and base.stat().st_nlink > 1:
            raise OSError("hard-linked database")
        paths.extend(
            [base, *(Path(str(base) + s) for s in ("-wal", "-shm", "-journal"))]
        )
    for i, left in enumerate(paths):
        for right in paths[:i]:
            if left == right or (
                left.exists() and right.exists() and left.samefile(right)
            ):
                raise OSError("conflicting paths")


def output_file(stack, path):
    return stack.enter_context(path.open("x", encoding="utf-8")) if path else sys.stdout


def run_audit(args, stack):
    options = Options(
        args.workers,
        args.max_in_flight
        if args.max_in_flight is not None
        else args.workers * 2
        if args.workers > 1
        else 1,
        args.batch_size,
    )
    check_paths(args.database, args.input, args.policy, args.output)
    policy = load_policy(args.policy)
    source = (
        sys.stdin.buffer
        if args.input == Path("-")
        else stack.enter_context(args.input.open("rb"))
    )
    db = stack.enter_context(storage.database(args.database)) if args.database else None
    sink = output_file(stack, args.output)

    def report(summary):
        if summary["semantic_error"]:
            print(
                "Semantic analysis unavailable for one or more records.",
                file=sys.stderr,
            )
        if db is None and summary["state"] == "completed":
            counts = {
                k: summary[k] for k in ("PASS", "REVIEW", "VIOLATION") if summary[k]
            }
            errors = summary["outcomes"] - sum(counts.values())
            if errors:
                counts["ERROR"] = errors
            decisions = dict(sorted(counts.items()))
            print(
                f"Processed {summary['outcomes']} records. {decisions}", file=sys.stderr
            )
        else:
            print(storage.encode(summary), file=sys.stderr)

    run_pipeline(
        source,
        sink,
        policy,
        options,
        db=db,
        mode=args.mode,
        report=report,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="voiceguard",
        description="VoiceGuard independent voice-agent safety "
        "auditing. Phase 1 package information and streaming policy verification.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('voiceguard')}"
    )
    commands = parser.add_subparsers(dest="command")
    for name in ("bootstrap", "generate-data", "train", "evaluate"):
        commands.add_parser(name)
    audit = commands.add_parser("audit", help="Audit a JSONL file or stdin.")
    audit.add_argument(
        "--input", required=True, type=Path, help="Use - for binary stdin."
    )
    audit.add_argument("--policy", required=True, type=Path)
    audit.add_argument(
        "--mode", choices=("deterministic", "hybrid"), default="deterministic"
    )
    audit.add_argument("--workers", type=int, default=1)
    audit.add_argument("--max-in-flight", type=int)
    audit.add_argument(
        "--batch-size", type=int, default=64, help="Semantic windows per prediction."
    )
    audit.add_argument(
        "--database", type=Path, help="Explicit local SQLite ledger path."
    )
    query = commands.add_parser(
        "query", help="Export matching ingestion attempts as JSONL."
    )
    dashboard = commands.add_parser(
        "dashboard", help="Open a local read-only reviewer."
    )
    dashboard.add_argument(
        "--database", type=Path, default=Path("output/phase5/smoke/audit.sqlite")
    )
    dashboard.add_argument("--port", type=int, default=8080)
    query.add_argument("--database", type=Path, required=True)
    query.add_argument("--run-id", type=int)
    query.add_argument("--call-id", help="Pseudonymous call_id from an audit result.")
    for field in ("decision", "processing-status", "severity", "policy-id"):
        query.add_argument("--" + field)
    for command in (audit, query):
        command.add_argument(
            "--output", type=Path, help="Create a new UTF-8 JSONL file."
        )
    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        return 0
    try:
        with ExitStack() as stack:
            if args.command == "dashboard":
                from .dashboard import serve

                serve(args.database, args.port)
            elif args.command == "query":
                check_paths(args.database, args.output)
                db = stack.enter_context(storage.database(args.database, readonly=True))
                sink = output_file(stack, args.output)
                for row in storage.query(
                    db,
                    run_id=args.run_id,
                    call_id=args.call_id,
                    decision=args.decision,
                    severity=args.severity,
                    processing_status=args.processing_status,
                    policy_id=args.policy_id,
                ):
                    print(storage.encode(row), file=sink)
            elif args.command == "audit":
                run_audit(args, stack)
            else:
                from .experiment import execute

                print(json.dumps(execute(args.command), allow_nan=False))
    except Invalid as exc:
        print(f"Invalid policy ({exc}).", file=sys.stderr)
        return 2
    except storage.SchemaError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error) as exc:
        detail = getattr(exc, "sqlite_errorname", type(exc).__name__)
        print(
            f"I/O failed ({detail}). Inspect paths, free space and database locks.",
            file=sys.stderr,
        )
        return 1
    except ValueError:
        print(
            "Invalid configuration, dataset or incompatible model artifact. "
            "Check DB suffix, workers (1..16), window (1..256) and batch (1..64).",
            file=sys.stderr,
        )
        return 2
    except KeyboardInterrupt:
        print(
            "Audit interrupted. Replay input to recover committed attempts.",
            file=sys.stderr,
        )
        return 130
    return 0
