"""Model loading, training and threshold tuning.

`get_engine()` returns a process-wide `FailureHandlingEngine`. On first use it
loads artifacts from backend/models/; if they are missing or were produced by an
incompatible library version it trains them from backend/data/ (≈30 s), so a
fresh clone works with no manual step.

Backend selection (env INTENT_BACKEND):
  auto       ensemble (TF-IDF + DistilBERT) if models/distilbert-finbuddy/ exists and torch is
             installed, otherwise TF-IDF alone
  tfidf      always the TF-IDF classifier
  distilbert DistilBERT alone (fails loudly if unavailable)
  ensemble   TF-IDF + DistilBERT (fails loudly if DistilBERT is unavailable)
"""
from __future__ import annotations

import contextlib
import csv
import json
import logging
import os
import threading
import time
from dataclasses import fields
from pathlib import Path

import numpy as np

from .engine import FailureHandlingEngine, Thresholds
from .intent import DistilBertIntentClassifier, EnsembleIntentClassifier, TfidfIntentClassifier
from .sentiment import SentimentAnalyzer
from .similarity import SemanticIndex
from .text import model_input

log = logging.getLogger("finbuddy.nlu")

BACKEND_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BACKEND_DIR / "data"
MODEL_DIR = Path(os.environ.get("FINBUDDY_MODEL_DIR", BACKEND_DIR / "models"))
INTENT_PATH = MODEL_DIR / "intent_tfidf.joblib"
SENTIMENT_PATH = MODEL_DIR / "sentiment_phrasebank.joblib"
INDEX_PATH = MODEL_DIR / "semantic_index.joblib"
META_PATH = MODEL_DIR / "metadata.json"
DISTILBERT_DIR = MODEL_DIR / "distilbert-finbuddy"
# Blocking a correct answer costs the user one clarification turn; delivering a
# wrong answer can mislead them about their money. Weighted accordingly.
COST_FALSE_BLOCK = 0.5

_lock = threading.Lock()
_engine: FailureHandlingEngine | None = None
_meta: dict = {}
_default_backend: str | None = None


def configure(backend: str | None) -> None:
    """Set the backend used by get_engine() (call before first use, e.g. at app startup)."""
    global _default_backend, _engine
    _default_backend = backend
    _engine = None


def read_csv(name: str, label: str = "intent") -> tuple[list[str], list[str]]:
    with (DATA_DIR / name).open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return [r["text"] for r in rows], [r[label] for r in rows]


def _sklearn_version() -> str:
    import sklearn

    return sklearn.__version__


def _numpy_major() -> str:
    return np.__version__.split(".")[0]


def tune_thresholds(clf, index: SemanticIndex, val_x: list[str], val_y: list[str]) -> Thresholds:
    """Tune the two similarity thresholds on the validation split (never on test).

    * min_intent_similarity: the semantic-mismatch rule blocks an otherwise
      confident answer. A threshold is worth having only if it blocks more wrong
      answers than right ones, so candidates are scored by
      utility = wrong_caught − COST_FALSE_BLOCK × correct_blocked
      among confident predictions. If nothing is positive, the rule is kept as a
      rarely-firing safety net at the 0.5th percentile of correct predictions.
    * min_domain_similarity: 2nd percentile of in-domain validation queries
      (combined with a no-finance-vocabulary condition in the engine).
    """
    preds = clf.predict([model_input(x) for x in val_x])
    confident = []                 # (intent_similarity, correct) for predictions the policy would answer
    correct_sims, domain_sims = [], []
    base = Thresholds()
    for x, y, p in zip(val_x, val_y, preds, strict=True):
        if y == "out_of_domain":
            continue
        r = index.query(model_input(x), p.intent)
        domain_sims.append(r.domain_similarity)
        if p.intent == y:
            correct_sims.append(r.intent_similarity)
        if p.confidence >= base.confidence_ask and p.score_gap >= base.gap_ask:
            confident.append((r.intent_similarity, p.intent == y))
    floor = float(np.percentile(correct_sims, 0.5))
    best_tau, best_utility = floor, 0.0
    for tau in np.linspace(0.05, 0.45, 41):
        caught = sum(1 for s, ok in confident if s < tau and not ok)
        blocked = sum(1 for s, ok in confident if s < tau and ok)
        utility = caught - COST_FALSE_BLOCK * blocked
        if utility > best_utility:
            best_tau, best_utility = float(tau), utility
    t = Thresholds()
    t.min_intent_similarity = round(max(best_tau, 0.05), 3)
    t.min_domain_similarity = round(float(np.clip(np.percentile(domain_sims, 2), 0.10, 0.35)), 3)
    return t


def train_all(save: bool = True) -> dict:
    """Train the TF-IDF intent model, sentiment model and semantic index; tune thresholds."""
    started = time.time()
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    tr_x, tr_y = read_csv("intent_train.csv")
    va_x, va_y = read_csv("intent_val.csv")

    log.info("Training TF-IDF intent classifier on %d examples", len(tr_x))
    clf = TfidfIntentClassifier.train(tr_x, tr_y)
    temperature = clf.calibrate(va_x, va_y)
    index = SemanticIndex.build(tr_x, tr_y)

    pb_x, pb_y = read_csv("phrasebank_train.csv", label="sentiment")
    senti = SentimentAnalyzer.train(pb_x, pb_y)
    pb_tx, pb_ty = read_csv("phrasebank_test.csv", label="sentiment")
    senti_acc = float(np.mean([p == y for p, y in zip(senti.pipeline.predict(pb_tx), pb_ty, strict=True)]))

    thresholds = tune_thresholds(clf, index, va_x, va_y)
    meta = {
        "trained_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "sklearn": _sklearn_version(),
        "numpy_major": _numpy_major(),
        "train_seconds": round(time.time() - started, 1),
        "intent": {"backend": clf.name, "labels": len(clf.labels), "train_size": len(tr_x),
                   "val_size": len(va_x), "temperature": round(temperature, 4)},
        "sentiment": {"backend": senti.name, "phrasebank_test_accuracy": round(senti_acc, 4)},
        # Only the data-tuned values are persisted; policy constants live in code (Thresholds).
        "tuned_thresholds": {"min_intent_similarity": thresholds.min_intent_similarity,
                             "min_domain_similarity": thresholds.min_domain_similarity},
    }
    if save:
        clf.save(INTENT_PATH)
        senti.save(SENTIMENT_PATH)
        index.save(INDEX_PATH)
        META_PATH.write_text(json.dumps(meta, indent=2))
        log.info("Saved NLU artifacts to %s (%.1fs)", MODEL_DIR, time.time() - started)
    return {"classifier": clf, "index": index, "sentiment": senti, "meta": meta}


def _artifacts_ok() -> bool:
    if not all(p.exists() for p in (INTENT_PATH, SENTIMENT_PATH, INDEX_PATH, META_PATH)):
        return False
    try:
        meta = json.loads(META_PATH.read_text())
        # Pickled sklearn/numpy objects are only portable within a version family.
        return (meta.get("sklearn") == _sklearn_version() and meta.get("numpy_major") == _numpy_major()
                and "tuned_thresholds" in meta)
    except (OSError, ValueError):
        return False


def _thresholds_from(meta: dict) -> Thresholds:
    known = {f.name for f in fields(Thresholds)}
    return Thresholds(**{k: v for k, v in meta.get("tuned_thresholds", {}).items() if k in known})


def _load_distilbert(required: bool):
    if not (DISTILBERT_DIR / "config.json").exists():
        if required:
            raise RuntimeError(f"{DISTILBERT_DIR} does not exist: run: python -m scripts.train_distilbert")
        return None
    try:
        return DistilBertIntentClassifier(DISTILBERT_DIR)
    except ImportError:
        if required:
            raise
        log.warning("DistilBERT model found but torch/transformers are not installed: using TF-IDF")
        return None


def _load_classifier(choice: str):
    if choice not in ("auto", "tfidf", "distilbert", "ensemble"):
        raise ValueError(f"Unknown INTENT_BACKEND '{choice}' (use auto | tfidf | distilbert | ensemble)")
    tfidf = TfidfIntentClassifier.load(INTENT_PATH)
    if choice == "tfidf":
        return tfidf
    bert = _load_distilbert(required=choice in ("distilbert", "ensemble"))
    if bert is None:
        return tfidf
    if choice == "distilbert":
        return bert
    return EnsembleIntentClassifier([tfidf, bert])


def build_engine(backend: str | None = None) -> FailureHandlingEngine:
    global _meta
    if not _artifacts_ok():
        log.info("NLU artifacts missing or stale: training now (one-off, ~30s)")
        train_all(save=True)
    meta = json.loads(META_PATH.read_text())
    choice = (backend or _default_backend or os.environ.get("INTENT_BACKEND", "auto")).lower()
    clf = _load_classifier(choice)
    index = SemanticIndex.load(INDEX_PATH)
    if clf.name == meta["intent"]["backend"]:
        thresholds = _thresholds_from(meta)
    else:
        # Calibration and similarity thresholds depend on the classifier: fit them once
        # for this backend on the validation split, then cache them in metadata.json.
        cache = meta.setdefault("backends", {})
        if clf.name not in cache:
            log.info("Calibrating %s on the validation split (one-off)", clf.name)
            va_x, va_y = read_csv("intent_val.csv")
            entry = {}
            if isinstance(clf, EnsembleIntentClassifier):
                entry["temperature"] = round(clf.calibrate([model_input(x) for x in va_x], va_y), 4)
            tuned = tune_thresholds(clf, index, va_x, va_y)
            entry.update(min_intent_similarity=tuned.min_intent_similarity,
                         min_domain_similarity=tuned.min_domain_similarity)
            cache[clf.name] = entry
            META_PATH.write_text(json.dumps(meta, indent=2))
        entry = dict(cache[clf.name])
        if "temperature" in entry:
            clf.temperature = entry.pop("temperature")
        thresholds = Thresholds(**entry)
    _meta = {**meta, "active_backend": clf.name, "active_temperature": round(clf.temperature, 4),
             "active_thresholds": thresholds.as_dict()}
    return FailureHandlingEngine(clf, index, SentimentAnalyzer.load(SENTIMENT_PATH), thresholds)


def get_engine() -> FailureHandlingEngine:
    global _engine
    if _engine is None:
        with _lock:
            if _engine is None:
                _engine = build_engine()
    return _engine


def model_info() -> dict:
    get_engine()
    info = dict(_meta)
    eval_path = BACKEND_DIR / "reports" / "evaluation.json"
    if eval_path.exists():
        with contextlib.suppress(ValueError):
            info["evaluation"] = json.loads(eval_path.read_text())
    manifest = DATA_DIR / "data_manifest.json"
    if manifest.exists():
        info["datasets"] = json.loads(manifest.read_text())
    return info
