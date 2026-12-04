"""Ordered bounded scheduling, commit acknowledgements and run instrumentation."""

import sqlite3
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import asdict, dataclass
from functools import partial
from threading import Lock
from time import perf_counter
from typing import BinaryIO, TextIO

from . import storage
from .engine import audit_call
from .policy import Policy
from .stream import assess, frames


@dataclass(frozen=True)
class Options:
    workers: int = 1
    max_in_flight: int = 1
    batch_size: int = 64

    def __post_init__(self):
        for name, cap in (("workers", 16), ("max_in_flight", 256), ("batch_size", 64)):
            value = getattr(self, name)
            if type(value) is not int or not 1 <= value <= cap:
                raise ValueError(f"invalid {name} (expected 1..{cap})")


def ordered(source, policy, evaluator, options, metrics, error_coverage):
    def work(raw, received):
        started = perf_counter()
        item = assess(raw, policy, evaluator, error_coverage)
        return item, started - received, perf_counter() - started, received

    records = frames(source, policy.limits.line_bytes)
    if options.workers == 1:
        for raw in records:
            metrics["received"] += 1
            metrics["peak_in_flight"] = 1
            yield work(raw, perf_counter())
        return
    pending = deque()
    pool = ThreadPoolExecutor(options.workers)
    try:
        for raw in records:
            metrics["received"] += 1
            pending.append(pool.submit(work, raw, perf_counter()))
            metrics["peak_in_flight"] = max(metrics["peak_in_flight"], len(pending))
            if len(pending) == options.max_in_flight:
                yield pending.popleft().result()
        while pending:
            yield pending.popleft().result()
    finally:
        pool.shutdown(wait=True, cancel_futures=True)


def run_pipeline(
    source: BinaryIO,
    sink: TextIO,
    policy: Policy,
    options: Options,
    *,
    db=None,
    evaluator=None,
    mode="deterministic",
    report=None,
    observe=None,
) -> dict:
    """Single writer. Optional observe(line, seconds) receives durable latency."""
    started = perf_counter()
    config = dict(
        mode=mode,
        policy_version=policy.version,
        policy_fingerprint=policy.fingerprint,
        **asdict(options),
    )
    metrics = dict.fromkeys(
        (
            "received",
            "valid",
            "invalid",
            "audited",
            "stored",
            "duplicate",
            "revision_conflict",
            "integrity_conflict",
            "worker_error",
            "semantic_error",
            "processing_errors",
            "persistence_failures",
            "PASS",
            "REVIEW",
            "VIOLATION",
            "outcomes",
            "emitted",
            "peak_in_flight",
            "queue_seconds",
            "evaluation_seconds",
            "write_seconds",
            "latency_seconds",
            "max_latency_seconds",
        ),
        0,
    )
    runtime = ExitStack()
    run_id = None
    state = "failed"
    try:
        if mode not in ("hybrid", "deterministic"):
            raise ValueError("unknown audit mode")
        if mode == "hybrid" and evaluator is None:
            from threadpoolctl import threadpool_limits

            from .experiment import selected_model
            from .hybrid import REVIEW_POLICY, audit_hybrid
            from .semantic import VERSION

            runtime.enter_context(threadpool_limits(limits=1))
            try:
                model = selected_model()
            except (ValueError, OSError):
                model = None
            config.update(
                model_version=VERSION if model else None,
                model_fingerprint=model.model_id if model else None,
                settings_fingerprint=model.settings_id if model else None,
                operational_policy=REVIEW_POLICY,
            )
            evaluator = partial(
                audit_hybrid,
                model=model,
                batch_size=options.batch_size,
                prediction_lock=Lock() if options.workers > 1 else None,
            )
        coverage = (
            "unprocessable; semantic analysis unavailable" if mode == "hybrid" else None
        )
        results = ordered(
            source, policy, evaluator or audit_call, options, metrics, coverage
        )
        runtime.callback(results.close)
        if db is not None:
            run_id = storage.start_run(db, config)
        for line, (item, queue, evaluation, received) in enumerate(results, 1):
            metrics["queue_seconds"] += queue
            metrics["evaluation_seconds"] += evaluation
            metrics["invalid" if item.outcome == "invalid" else "valid"] += 1
            if db is None:
                row = dict(source_line=line, **asdict(item.result))
                outcome = item.outcome
            else:
                before = perf_counter()
                row = storage.record(db, run_id, line, item)
                metrics["write_seconds"] += perf_counter() - before
                outcome = row["outcome"]
            latency = perf_counter() - received
            metrics["latency_seconds"] += latency
            metrics["max_latency_seconds"] = max(
                metrics["max_latency_seconds"], latency
            )
            metrics["outcomes"] += 1
            if outcome in ("audited", "stored", "duplicate"):
                metrics["audited"] += 1
            else:
                metrics["processing_errors"] += 1
            if outcome not in ("audited", "invalid"):
                metrics[outcome] += 1
            if row["decision"]:
                metrics[row["decision"]] += 1
            if observe:
                observe(line, latency)
            print(storage.encode(row), file=sink, flush=True)
            metrics["emitted"] += 1
        state = "completed"
    except sqlite3.Error:
        metrics["persistence_failures"] += 1
        raise
    except KeyboardInterrupt:
        state = "interrupted"
        raise
    finally:
        runtime.close()
        elapsed = perf_counter() - started
        summary = dict(
            run_id=run_id,
            state=state,
            config=config,
            **metrics,
            elapsed_seconds=elapsed,
            records_per_second=metrics["outcomes"] / elapsed if elapsed else 0,
        )
        try:
            if run_id is not None:
                storage.finish_run(db, run_id, state, summary)
        except sqlite3.Error:
            summary["persistence_failures"] += 1
            summary["state"] = "failed"
            raise
        finally:
            if report:
                report(summary)
    return summary
