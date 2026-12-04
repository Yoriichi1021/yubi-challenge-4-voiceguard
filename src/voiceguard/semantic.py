"""Sparse per-label logistic models and data-only model persistence."""

import gzip
import json
import platform
import re
import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import sklearn
from scipy.sparse import hstack
from scipy.special import expit
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import fbeta_score

from .corpus import LABELS, SEED, Window, normalize
from .domain import digest

VERSION = "tfidf-context-1"
DIRECTORY = Path("output/semantic")
MODES = ("word", "combined")
MAX_TARGET = 600
MAX_CONTEXT = 240
MIN_KNOWN = 0.34
WORDS = re.compile(r"[^\W\d_]+", re.UNICODE)


def target(w):
    return re.sub(r"\d+", " number ", normalize(w.text[:MAX_TARGET]))


def context(w):
    prev = WORDS.findall(normalize(w.previous[-MAX_CONTEXT:]))
    # Separate vocabulary namespace for attribution and short reply interactions.
    words = WORDS.findall(target(w))
    role = w.speaker + "_" + w.previous_speaker + "_"
    features = [role + x for x in prev]
    if len(words) <= 8:
        features.extend(role + "_".join(words[:2]) + "_" + x for x in prev)
    return " ".join([w.speaker, *features])


def channels(mode):
    word = dict(ngram_range=(1, 2), max_features=8000, sublinear_tf=True)
    specs = [(target, word, 1.0)]
    if mode == "combined":
        specs.extend(
            [
                (
                    target,
                    dict(
                        analyzer="char_wb",
                        ngram_range=(3, 5),
                        max_features=12000,
                        sublinear_tf=True,
                    ),
                    1.0,
                ),
            ]
        )
    specs.append((context, dict(max_features=3000), 0.4))
    return specs


def truth(samples):
    return np.array([[k in s.labels for k in LABELS] for s in samples], dtype=int)


def eligible(w):
    return np.array([w.speaker == "agent"] * 4 + [w.speaker == "customer"])


@dataclass(frozen=True)
class Prediction:
    scores: tuple[float, ...]
    abstention: str | None


class Detector:
    def __init__(self, mode, vectors, weights, bias, bands, training_hash):
        self.mode = mode
        self.vectors = vectors
        self.weights = weights
        self.bias = bias
        self.bands = bands
        self.training_hash = training_hash
        self.model_id = digest(self.parameters())
        self.settings_id = digest(
            [VERSION, self.bands.tolist(), MIN_KNOWN, MAX_TARGET, MAX_CONTEXT]
        )

    def parameters(self):
        return {
            "version": VERSION,
            "mode": self.mode,
            "sklearn": sklearn.__version__,
            "python": platform.python_version(),
            "labels": list(LABELS),
            "seed": SEED,
            "training_hash": self.training_hash,
            "weights": self.weights.tolist(),
            "bias": self.bias.tolist(),
            "channels": [
                {
                    "vocabulary": {k: int(v) for k, v in vec.vocabulary_.items()},
                    "idf": vec.idf_.tolist(),
                }
                for vec in self.vectors
            ],
        }

    def matrix(self, windows):
        blocks = []
        for (field, _, scale), vec in zip(
            channels(self.mode), self.vectors, strict=True
        ):
            blocks.append(vec.transform(field(w) for w in windows) * scale)
        return hstack(blocks, format="csr")

    def predict(self, windows: list[Window]) -> list[Prediction]:
        if not windows:
            return []
        scores = expit(self.matrix(windows) @ self.weights.T + self.bias)
        out = []
        for row, w in zip(scores, windows, strict=True):
            words = WORDS.findall(target(w))
            known = sum(t in self.vectors[0].vocabulary_ for t in words)
            reason = None
            if len(words) < 3:
                reason = "insufficient_text"
            elif len(w.text) > MAX_TARGET:
                reason = "target_truncated"
            elif known / len(words) < MIN_KNOWN:
                reason = "low_vocabulary_coverage"
            out.append(Prediction(tuple(float(x) for x in row * eligible(w)), reason))
        return out

    def save(self, path):
        body = {"parameters": self.parameters(), "bands": self.bands.tolist()}
        data = json.dumps(
            {"body": body, "checksum": digest(body)}, separators=(",", ":")
        ).encode()
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp")
        temp.write_bytes(gzip.compress(data, mtime=0))
        temp.replace(path)


def fit(train, validation, mode, training_hash):
    if mode not in MODES:
        raise ValueError("Unknown feature configuration")
    labeled = [s for s in train if not s.ambiguous]
    windows = [s.window for s in labeled]
    vectors = []
    blocks = []
    for field, settings, scale in channels(mode):
        vec = TfidfVectorizer(**settings)
        blocks.append(vec.fit_transform(field(w) for w in windows) * scale)
        vectors.append(vec)
    matrix = hstack(blocks, format="csr")
    labels = truth(labeled)
    weights = []
    bias = []
    for i in range(len(LABELS)):
        lr = LogisticRegression(
            C=3,
            solver="liblinear",
            class_weight="balanced",
            random_state=SEED,
            max_iter=300,
        )
        lr.fit(matrix, labels[:, i])
        weights.append(lr.coef_[0])
        bias.append(lr.intercept_[0])
    detector = Detector(
        mode,
        vectors,
        np.array(weights),
        np.array(bias),
        np.zeros((len(LABELS), 2)),
        training_hash,
    )
    rows = [s for s in validation if not s.ambiguous]
    scores = np.array([p.scores for p in detector.predict([s.window for s in rows])])
    y = truth(rows)
    bands = []
    for i in range(len(LABELS)):
        # Maximize F1 for high concern, F2 for review intake. Ties favor precision.
        grid = np.arange(10, 91, 5) / 100

        def best(beta, thresholds, i=i):
            return max(
                thresholds,
                key=lambda t: (
                    fbeta_score(y[:, i], scores[:, i] >= t, beta=beta, zero_division=0),
                    t,
                ),
            )

        high = best(1, grid)
        low = best(2, grid[grid < high]) if high > grid[0] else high / 2
        bands.append((low, high))
    return Detector(
        mode, vectors, np.array(weights), np.array(bias), np.array(bands), training_hash
    )


def load_model(path: Path):
    """Load bounded numeric data for a closed architecture."""
    try:
        with gzip.open(path, "rb") as file:
            raw = file.read(8_000_001)
        if len(raw) > 8_000_000:
            raise ValueError
        envelope = json.loads(raw)
        body = envelope["body"]
        p = body["parameters"]
        if (
            digest(body) != envelope["checksum"]
            or p["version"] != VERSION
            or p["sklearn"] != sklearn.__version__
            or p["python"] != platform.python_version()
            or p["mode"] not in MODES
            or p["labels"] != list(LABELS)
            or p["seed"] != SEED
        ):
            raise ValueError
        vectors = []
        width = 0
        for (_, settings, _), item in zip(
            channels(p["mode"]), p["channels"], strict=True
        ):
            vocab = item["vocabulary"]
            idf = np.asarray(item["idf"], dtype=float)
            if (
                not 0 < len(vocab) <= settings["max_features"]
                or set(vocab.values()) != set(range(len(vocab)))
                or idf.shape != (len(vocab),)
                or not np.isfinite(idf).all()
                or min(idf) < 1
            ):
                raise ValueError
            vec = TfidfVectorizer(vocabulary=vocab, **settings)
            vec.idf_ = idf
            vectors.append(vec)
            width += len(vocab)
        weights, bias, bands = (
            np.asarray(x, dtype=float) for x in (p["weights"], p["bias"], body["bands"])
        )
        n = len(LABELS)
        if (
            weights.shape != (n, width)
            or bias.shape != (n,)
            or bands.shape != (n, 2)
            or not all(np.isfinite(x).all() for x in (weights, bias, bands))
            or not (
                (0 < bands[:, 0]) & (bands[:, 0] < bands[:, 1]) & (bands[:, 1] < 1)
            ).all()
        ):
            raise ValueError
        return Detector(p["mode"], vectors, weights, bias, bands, p["training_hash"])
    except (
        OSError,
        EOFError,
        zlib.error,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RecursionError,
    ) as exc:
        raise ValueError("Unavailable or incompatible semantic model") from exc
