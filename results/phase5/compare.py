"""Compare saved measurements and independently inventory the daily input bytes."""

import argparse
import hashlib
import json
from pathlib import Path


def inventory(path, expected):
    checksum = hashlib.sha256()
    calls = events = event_bytes = turns = 0
    max_turns = 0
    min_turns = None
    with path.open("rb") as stream:
        for raw in stream:
            checksum.update(raw)
            row = json.loads(raw)
            calls += 1
            length = len(row["turns"])
            turns += length
            max_turns = max(max_turns, length)
            min_turns = length if min_turns is None else min(min_turns, length)
            events += len(row["events"])
            event_bytes += sum(
                len(json.dumps(e, separators=(",", ":")).encode("ascii"))
                for e in row["events"]
            )
    if checksum.hexdigest() != expected["sha256"] or calls != expected["unique"]:
        raise ValueError("daily input fingerprint or logical count differs")
    return dict(
        events=events,
        turns=turns,
        min_turns=min_turns,
        max_turns=max_turns,
        mean_event_json_bytes=event_bytes / events,
        mean_call_jsonl_bytes=path.stat().st_size / calls,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--runs",
        type=Path,
        required=True,
        help="parent of unbatched, inline, threaded and daily run directories",
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="new comparison JSON"
    )
    args = parser.parse_args()

    def read(name):
        return json.loads((args.runs / name / "measurement.json").read_bytes())

    baseline, selected, threaded, daily = map(
        read, ("unbatched", "inline", "threaded", "daily")
    )
    for run, workers, batch in (
        (baseline, 1, 1),
        (selected, 1, 64),
        (threaded, 2, 64),
        (daily, 1, 64),
    ):
        config = run["summary"]["config"]
        if (config["mode"], config["workers"], config["batch_size"]) != (
            "hybrid",
            workers,
            batch,
        ):
            raise ValueError("comparison configuration differs")
    if daily["workload"]["unique"] != 100000 or daily["workload"]["records"] != 100000:
        raise ValueError("expected 100,000 distinct calls")
    for other in (baseline, threaded):
        if (
            other["workload"] != selected["workload"]
            or other["reconciliation"] != selected["reconciliation"]
        ):
            raise ValueError("comparison input or durable output differs")
    rate = daily["records_per_second"]
    result = dict(
        comparison_records=selected["workload"]["records"],
        comparison_input_sha256=selected["workload"]["sha256"],
        comparison_output_sha256=selected["reconciliation"]["output_sha256"],
        inline_batch64_vs_inline_batch1=baseline["wall_seconds"]
        / selected["wall_seconds"],
        inline_batch64_vs_two_worker_batch64=threaded["wall_seconds"]
        / selected["wall_seconds"],
        daily_records_per_second=rate,
        measured_daily_seconds=daily["wall_seconds"],
        daily_average_required=100000 / 86400,
        million_average_required=1000000 / 86400,
        capacity_multiple_daily=rate / (100000 / 86400),
        capacity_multiple_million=rate / (1000000 / 86400),
        projected_100k_seconds=100000 / rate,
        projected_million_seconds=1000000 / rate,
        observed_review_fraction=daily["summary"]["REVIEW"]
        / daily["summary"]["stored"],
        projected_million_reviews=daily["summary"]["REVIEW"] * 10,
        million_estimate_basis="linear projection from the 100,000-call run",
        workload_inventory=inventory(
            args.runs / "daily" / "input.jsonl", daily["workload"]
        ),
        limitations=[
            "Short synthetic English calls with complete-file ingestion.",
            "Single local host, one run per configuration, uncontrolled OS cache.",
            "Projection assumes the same call mix and sustained service rate.",
        ],
    )
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
