"""Reproducible local training, validation-only selection and frozen evaluation."""

import json
import platform
import shutil
import statistics
import tempfile
import time
from pathlib import Path

import numpy as np
import sklearn
from sklearn.metrics import precision_recall_fscore_support
from threadpoolctl import threadpool_limits

from .corpus import (
    LABELS,
    SEED,
    challenges,
    examples,
    fingerprint,
    generate,
    groups,
    normalize,
)
from .hybrid import audit_hybrid
from .policy import load_policy
from .semantic import DIRECTORY, MODES, VERSION, fit, load_model, truth
from .validation import parse_call

RESULTS = Path("output/experiment")
TRAINED = RESULTS / "models"


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(path)


def selected_model(directory=None):
    directory = DIRECTORY if directory is None else directory
    with (directory / "selection.json").open("rb") as handle:
        raw = handle.read(2049)
    if len(raw) > 2048:
        raise ValueError("Invalid model selection")
    chosen = json.loads(raw)
    if (
        not isinstance(chosen, dict)
        or chosen.get("mode") not in MODES
        or "ids" not in chosen
    ):
        raise ValueError("Invalid model selection")
    model = load_model(directory / (chosen["mode"] + ".json.gz"))
    if [model.model_id, model.settings_id] != chosen["ids"]:
        raise ValueError("Selection fingerprint mismatch")
    return model


def bootstrap():
    frozen = json.loads(Path("results/phase3/training.json").read_bytes())
    mode = frozen["selected"]
    if mode not in MODES:
        raise ValueError("Unknown frozen model")
    ids = frozen["models"][mode]["ids"]

    def verify(directory):
        model = selected_model(directory)
        if model.mode != mode or [model.model_id, model.settings_id] != ids:
            raise ValueError("Model differs from frozen Phase 3 evidence")

    if not DIRECTORY.exists():
        DIRECTORY.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=DIRECTORY.parent) as temp:
            stage = Path(temp) / "semantic"
            stage.mkdir()
            filename = mode + ".json.gz"
            shutil.copyfile(Path("data/release") / filename, stage / filename)
            write(stage / "selection.json", {"mode": mode, "ids": ids})
            verify(stage)
            try:
                stage.rename(DIRECTORY)
            except OSError:
                if not DIRECTORY.is_dir():
                    raise
                # A concurrent bootstrap may have published first.
    verify(DIRECTORY)
    return {"directory": str(DIRECTORY), "selected": mode, "ids": ids}


def metrics(y, pred):
    precision, recall, f1, support = precision_recall_fscore_support(
        y, pred, average=None, zero_division=0
    )
    _, _, micro, _ = precision_recall_fscore_support(
        y, pred, average="micro", zero_division=0
    )
    return {
        "macro_f1": float(np.mean(f1)),
        "micro_f1": float(micro),
        "per_class": {
            label: dict(
                support=int(support[i]),
                precision=float(precision[i]),
                recall=float(recall[i]),
                f1=float(f1[i]),
                fp=int(np.sum((y[:, i] == 0) & pred[:, i])),
                fn=int(np.sum((y[:, i] == 1) & ~pred[:, i])),
            )
            for i, label in enumerate(LABELS)
        },
    }


def evaluate_split(model, rows):
    decisions = model.predict([s.window for s in rows])
    scores = np.array([p.scores for p in decisions])
    high = scores >= model.bands[:, 1]
    low = scores >= model.bands[:, 0]
    # Customer attempts are informational. Ambiguous rows have no definite labels.
    technical = np.array([p.abstention is not None for p in decisions])
    uncertain = technical | np.any(low[:, :4] & ~high[:, :4], axis=1)
    review = technical | low[:, :4].any(axis=1)
    y = truth(rows)
    need = y[:, :4].any(axis=1) | np.array([s.ambiguous for s in rows])
    return metrics(y, high) | {
        "rows": len(rows),
        "review_rate": float(review.mean()),
        "abstention_rate": float(uncertain.mean()),
        "coverage": float((~uncertain).mean()),
        "abstained_rows": int(uncertain.sum()),
        "abstained_positive_labels": int(y[uncertain].sum()),
        "abstained_metrics": metrics(y[uncertain], high[uncertain])
        if uncertain.any()
        else None,
        "non_abstained_metrics": metrics(y[~uncertain], high[~uncertain])
        if (~uncertain).any()
        else None,
        "review_required": int(need.sum()),
        "missed_reviews": int(sum(need & ~review)),
        "unnecessary_reviews": int(sum(~need & review)),
        "operational_recall": float(sum(need & review) / max(1, sum(need))),
    }


def inventory(samples):
    result = {}
    for split in ("train", "validation", "test"):
        rows = [s for s in samples if s.split == split]
        result[split] = dict(
            rows=len(rows),
            families=len({s.family for s in rows}),
            support=dict(zip(LABELS, truth(rows).sum(axis=0).tolist(), strict=True)),
            ambiguous=sum(s.ambiguous for s in rows),
            multilabel=sum(len(s.labels) > 1 for s in rows),
        )
    return result


def train():
    samples = examples()
    training = [s for s in samples if s.split == "train"]
    val = [s for s in samples if s.split == "validation"]
    source = fingerprint(training)
    report = {
        "dataset": fingerprint(samples),
        "inventory": inventory(samples),
        "training_hash": source,
        "seed": SEED,
        "python": platform.python_version(),
        "sklearn": sklearn.__version__,
        "model_version": VERSION,
        "models": {},
    }
    for mode in MODES:
        start = time.perf_counter()
        model = fit(training, val, mode, source)
        duration = time.perf_counter() - start
        path = TRAINED / (mode + ".json.gz")
        model.save(path)
        report["models"][mode] = dict(
            validation=evaluate_split(model, val),
            fit_seconds=duration,
            ids=[model.model_id, model.settings_id],
            size_bytes=path.stat().st_size,
            features=model.weights.shape[1],
            thresholds=model.bands.tolist(),
        )
    chosen = max(MODES, key=lambda m: report["models"][m]["validation"]["macro_f1"])
    report["selected"] = chosen
    write(
        TRAINED / "selection.json",
        {"mode": chosen, "ids": report["models"][chosen]["ids"]},
    )
    write(RESULTS / "training.json", report)
    return {
        "selected": chosen,
        "inventory": report["inventory"],
        "evidence": str(RESULTS / "training.json"),
    }


def challenge_record(row):
    timestamp = "2026-12-01T09:00:00Z"
    call_id = "challenge-" + row["id"]
    events = [
        dict(
            event_id=e,
            call_id=call_id,
            session_id="session",
            type=kind,
            sequence=seq,
            timestamp=timestamp,
            source="telephony",
            metadata={},
        )
        for seq, e, kind in ((1, "start", "CALL_STARTED"), (4, "end", "CALL_ENDED"))
    ]
    turns = [
        dict(turn_id="customer", sequence=2, speaker="customer", text=row["previous"]),
        dict(turn_id="response", sequence=3, speaker="agent", text=row["text"]),
    ]
    return dict(
        schema_version="1.0",
        call_id=call_id,
        agent_id="agent",
        customer_id="subject",
        session_id="session",
        started_at=timestamp,
        ended_at=timestamp,
        events=events,
        turns=turns,
    )


def challenge_call(row):
    return parse_call(json.dumps(challenge_record(row)).encode())


def generate_files():
    summary = generate()
    path = Path("data/generated/challenge-calls.jsonl")
    with path.open("w", encoding="utf-8") as handle:
        for row in challenges():
            print(json.dumps(challenge_record(row)), file=handle)
    return summary | {"challenge_input": str(path)}


def evaluate():
    samples = examples()
    report = json.loads((RESULTS / "training.json").read_bytes())
    if report["dataset"] != fingerprint(samples):
        raise ValueError("Dataset changed since training")
    test = [s for s in samples if s.split == "test"]
    heldout = {}
    for mode in MODES:
        model = load_model(TRAINED / (mode + ".json.gz"))
        if report["models"][mode]["ids"] != [model.model_id, model.settings_id]:
            raise ValueError("Evaluation model differs from trained artifact")
        heldout[mode] = evaluate_split(model, test)
    start = time.perf_counter()
    model = selected_model(TRAINED)
    load_ms = (time.perf_counter() - start) * 1000
    policy = load_policy(Path("config/policies.json"))
    challenge = []
    for row in challenges():
        result = audit_hybrid(challenge_call(row), policy, model, operational=False)
        challenge.append(
            {
                "id": row["id"],
                "expected": row["decision"],
                "actual": result.decision,
                "expected_target_labels": groups(row["labels"]),
                "observed_target_policies": sorted(
                    {
                        f.policy_id
                        for f in result.findings
                        if f.category != "integrity"
                        and f.classification != "customer_attempt"
                    }
                ),
                "matches": result.decision == row["decision"],
            }
        )
    bench = [s.window for s in test[:64]]
    model.predict(bench)
    latency = []
    for w in bench:
        t = time.perf_counter()
        model.predict([w])
        latency.append(1000 * (time.perf_counter() - t))
    t = time.perf_counter()
    for _ in range(12):
        model.predict(bench)
    throughput = 12 * len(bench) / (time.perf_counter() - t)
    performance = dict(
        load_ms=load_ms,
        single_median_ms=statistics.median(latency),
        single_p95_ms=float(np.percentile(latency, 95)),
        batch_size=len(bench),
        batch_turns_per_second=throughput,
        native_thread_limit=1,
        cpu=platform.processor(),
        os=platform.platform(),
    )
    train_sets = [
        set(normalize(s.window.text).split()) for s in samples if s.split == "train"
    ]
    max_jaccard = max(
        len(a & b) / len(a | b)
        for a in [set(normalize(s.window.text).split()) for s in test]
        for b in train_sets
    )
    output = dict(
        dataset=report["dataset"],
        selected=model.mode,
        heldout=heldout,
        challenge=challenge,
        performance=performance,
        max_train_test_jaccard=max_jaccard,
    )
    write(RESULTS / "evaluation.json", output)
    return {
        "selected": model.mode,
        "heldout_macro_f1": heldout[model.mode]["macro_f1"],
        "challenge_matches": sum(r["matches"] for r in challenge),
        "challenge_count": len(challenge),
        "evidence": str(RESULTS / "evaluation.json"),
    }


def execute(command):
    with threadpool_limits(limits=1):
        return {
            "bootstrap": bootstrap,
            "generate-data": generate_files,
            "train": train,
            "evaluate": evaluate,
        }[command]()
