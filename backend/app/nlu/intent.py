"""Banking77 intent classification with calibrated confidence.

Two interchangeable backends implement `IntentClassifier`:

* `TfidfIntentClassifier` (default): word + character n-gram TF-IDF with a
  multinomial logistic regression. Trains in well under a minute on a laptop,
  has no GPU/torch dependency, and is what ships in the shareable build.
* `DistilBertIntentClassifier` (optional): the report's proposed model:
  `distilbert-base-uncased` fine-tuned on Banking77 (WordPiece, max 64 tokens).
  Used automatically when `models/distilbert-banking77/` exists and
  torch/transformers are installed (see scripts/train_distilbert.py).

Raw classifier scores are not trustworthy probabilities, so both backends are
**temperature-scaled on the held-out validation split** (Guo et al., 2017). This
is what makes the decision thresholds in the report (confidence < 0.70 → ASK,
risky actions need ≥ 0.90) meaningful: after calibration a confidence of 0.7
corresponds to roughly 70 % empirical accuracy.
"""
from __future__ import annotations

import json
import logging
import math
import threading
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import numpy as np

log = logging.getLogger("finbuddy.nlu.intent")


@dataclass(frozen=True)
class IntentPrediction:
    intent: str
    confidence: float           # calibrated top-1 probability
    score_gap: float            # top-1 minus top-2 probability
    entropy: float              # normalised Shannon entropy in [0, 1]
    top_k: list[tuple[str, float]] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"intent": self.intent, "confidence": round(self.confidence, 4),
                "score_gap": round(self.score_gap, 4), "entropy": round(self.entropy, 4),
                "top_k": [{"intent": i, "p": round(p, 4)} for i, p in self.top_k]}


def softmax(logits: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    z = logits / max(temperature, 1e-6)
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def fit_temperature(logits: np.ndarray, y: np.ndarray) -> float:
    """Find T minimising validation NLL with a coarse-to-fine 1-D search
    (deterministic, no optimiser dependency)."""
    def nll(t: float) -> float:
        p = softmax(logits, t)[np.arange(len(y)), y]
        return float(-np.log(np.clip(p, 1e-12, 1.0)).mean())

    grid = np.exp(np.linspace(math.log(0.05), math.log(10.0), 80))
    best = min(grid, key=nll)
    fine = np.linspace(best * 0.8, best * 1.25, 60)
    return float(min(fine, key=nll))


def predictions_from_proba(proba: np.ndarray, labels: Sequence[str], k: int = 3) -> list[IntentPrediction]:
    out = []
    n = proba.shape[1]
    log_n = math.log(n)
    for row in proba:
        order = np.argsort(row)[::-1]
        top = [(labels[i], float(row[i])) for i in order[:k]]
        ent = float(-(row * np.log(np.clip(row, 1e-12, 1.0))).sum() / log_n)
        out.append(IntentPrediction(intent=top[0][0], confidence=top[0][1],
                                    score_gap=top[0][1] - top[1][1], entropy=ent, top_k=top))
    return out


class IntentClassifier(Protocol):
    name: str
    labels: list[str]
    temperature: float

    def logits(self, texts: Sequence[str]) -> np.ndarray: ...

    def predict(self, texts: Sequence[str]) -> list[IntentPrediction]: ...


class _CalibratedMixin:
    labels: list[str]
    temperature: float = 1.0

    def logits(self, texts: Sequence[str]) -> np.ndarray:  # pragma: no cover - abstract
        raise NotImplementedError

    def predict_proba(self, texts: Sequence[str]) -> np.ndarray:
        return softmax(self.logits(texts), self.temperature)

    def predict(self, texts: Sequence[str]) -> list[IntentPrediction]:
        return predictions_from_proba(self.predict_proba(texts), self.labels)

    def calibrate(self, texts: Sequence[str], intents: Sequence[str]) -> float:
        idx = {lab: i for i, lab in enumerate(self.labels)}
        y = np.array([idx[i] for i in intents])
        self.temperature = fit_temperature(self.logits(texts), y)
        return self.temperature


class TfidfIntentClassifier(_CalibratedMixin):
    name = "tfidf-logreg"

    def __init__(self, pipeline=None, labels: list[str] | None = None, temperature: float = 1.0):
        self.pipeline = pipeline
        self.labels = labels or []
        self.temperature = temperature

    @classmethod
    def train(cls, texts: Sequence[str], intents: Sequence[str], c: float = 20.0) -> TfidfIntentClassifier:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import FeatureUnion, Pipeline

        features = FeatureUnion([
            ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1,
                                     token_pattern=r"(?u)\b\w[\w']*\b")),
            ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=2)),
        ])
        pipe = Pipeline([("features", features),
                         ("clf", LogisticRegression(C=c, max_iter=3000))])
        pipe.fit(list(texts), list(intents))
        return cls(pipeline=pipe, labels=list(pipe.classes_))

    def logits(self, texts: Sequence[str]) -> np.ndarray:
        return self.pipeline.decision_function(list(texts))

    def save(self, path: Path) -> None:
        import joblib

        joblib.dump({"pipeline": self.pipeline, "labels": self.labels,
                     "temperature": self.temperature}, path)

    @classmethod
    def load(cls, path: Path) -> TfidfIntentClassifier:
        import joblib

        blob = joblib.load(path)
        return cls(blob["pipeline"], blob["labels"], blob["temperature"])


class DistilBertIntentClassifier(_CalibratedMixin):
    """Inference wrapper around a fine-tuned DistilBERT checkpoint directory
    (written by scripts/train_distilbert.py)."""

    name = "distilbert-banking77"
    max_length = 64

    def __init__(self, model_dir: Path):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self._torch = torch
        # One inference at a time: torch already parallelises a batch across cores, and
        # concurrent callers from the web server's thread pool would oversubscribe the CPU
        # (measured: throughput collapsing to ~3 req/s at 32 concurrent requests).
        self._lock = threading.Lock()
        self.name = f"distilbert:{Path(model_dir).name}"
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_dir)
        self.model.eval()
        torch.set_num_threads(max(1, min(4, torch.get_num_threads())))
        cfg = self.model.config
        self.labels = [cfg.id2label[i] for i in range(cfg.num_labels)]
        meta = model_dir / "calibration.json"
        self.temperature = json.loads(meta.read_text())["temperature"] if meta.exists() else 1.0

    def logits(self, texts: Sequence[str], batch_size: int = 64) -> np.ndarray:
        torch = self._torch
        chunks = []
        with self._lock, torch.inference_mode():
            for i in range(0, len(texts), batch_size):
                enc = self.tokenizer(list(texts[i:i + batch_size]), padding=True, truncation=True,
                                     max_length=self.max_length, return_tensors="pt")
                chunks.append(self.model(**enc).logits.float().numpy())
        return np.concatenate(chunks, axis=0)

    def save_calibration(self, model_dir: Path) -> None:
        (model_dir / "calibration.json").write_text(json.dumps({"temperature": self.temperature}))


class EnsembleIntentClassifier(_CalibratedMixin):
    """Average of the members' calibrated probabilities, re-calibrated as a whole.

    TF-IDF is strong on lexically distinctive phrasing and on the small FinBuddy
    intents; DistilBERT generalises better to paraphrases. Averaging them beats
    either alone on Banking77 test accuracy and on selective accuracy at the
    0.70 threshold (see reports/EVALUATION.md).
    """

    def __init__(self, members: Sequence[_CalibratedMixin], temperature: float = 1.0):
        labels = members[0].labels
        if any(m.labels != labels for m in members[1:]):
            raise ValueError("ensemble members must share the same label order")
        self.members = list(members)
        self.labels = labels
        self.temperature = temperature
        self.name = "ensemble(" + "+".join(m.name for m in members) + ")"

    def logits(self, texts: Sequence[str]) -> np.ndarray:
        avg = np.mean([m.predict_proba(texts) for m in self.members], axis=0)
        return np.log(np.clip(avg, 1e-12, 1.0))
