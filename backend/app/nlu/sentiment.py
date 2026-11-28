"""Customer sentiment / frustration detection.

Financial PhraseBank is the report's sentiment resource, but it contains
financial *news* sentences ("operating profit fell to EUR 2 mn"), not customer
messages: the report itself flags that customer-style text needs separate
handling (§5.3). So the signal combines two parts:

* a TF-IDF + logistic-regression classifier trained on PhraseBank, which
  captures negative financial events ("money was deducted", "loss", "fell");
* a customer-frustration lexicon (anger, urgency, repetition, ALL CAPS, "!!!")
  that PhraseBank cannot see.

`negativity` in [0, 1] is the max of the two, so either strong evidence alone is
enough. Very negative messages (>= HANDOFF threshold) trigger human hand-off.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

_FRUSTRATION = {
    # strong (0.9)
    "furious": 0.9, "outraged": 0.9, "disgusting": 0.9, "pathetic": 0.9, "useless": 0.85, "worst": 0.85,
    "fed up": 0.9, "sick of": 0.9, "scam bank": 0.9, "cheated": 0.9, "fraudsters": 0.85, "ridiculous": 0.8,
    "angry": 0.85, "terrible": 0.8, "horrible": 0.8, "unacceptable": 0.85, "lodge a complaint": 0.8,
    "stupid": 0.85, "hate": 0.85, "never again": 0.8, "waste of time": 0.85,
    # moderate (0.5-0.7)
    "frustrated": 0.75, "frustrating": 0.75, "annoyed": 0.65, "upset": 0.65, "disappointed": 0.6,
    "still not": 0.55, "again and again": 0.7, "third time": 0.7, "many times": 0.6, "nobody": 0.55,
    "no one": 0.5, "urgent": 0.5, "urgently": 0.5, "asap": 0.45, "worried": 0.5, "scared": 0.55,
    "panic": 0.6, "help me please": 0.5, "not working": 0.4, "doesn't work": 0.4,
}
_LEX_RE = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in sorted(_FRUSTRATION, key=len, reverse=True)) + r")\b", re.I)


@dataclass(frozen=True)
class Sentiment:
    label: str            # negative | neutral | positive
    negativity: float     # 0..1
    lexicon_hits: tuple[str, ...]
    model_negative: float

    def as_dict(self) -> dict:
        return {"label": self.label, "negativity": round(self.negativity, 3),
                "lexicon_hits": list(self.lexicon_hits), "model_negative": round(self.model_negative, 3)}


def lexicon_score(text: str) -> tuple[float, tuple[str, ...]]:
    hits = tuple(dict.fromkeys(h.lower() for h in _LEX_RE.findall(text)))
    score = max((_FRUSTRATION[h] for h in hits), default=0.0)
    if len(hits) >= 2:
        score = min(1.0, score + 0.1)
    letters = [c for c in text if c.isalpha()]
    if len(letters) >= 12 and sum(c.isupper() for c in letters) / len(letters) > 0.7:
        score = max(score, 0.6)  # shouting
    if text.count("!") >= 3:
        score = min(1.0, max(score, 0.45) + 0.1)
    return score, hits


class SentimentAnalyzer:
    name = "phrasebank-tfidf+lexicon"

    def __init__(self, pipeline=None):
        self.pipeline = pipeline

    @classmethod
    def train(cls, texts: Sequence[str], labels: Sequence[str]) -> SentimentAnalyzer:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline

        pipe = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2)),
                         ("clf", LogisticRegression(C=8.0, max_iter=2000, class_weight="balanced"))])
        pipe.fit(list(texts), list(labels))
        return cls(pipe)

    def model_proba(self, texts: Sequence[str]) -> list[dict]:
        if self.pipeline is None:
            return [{"negative": 0.0, "neutral": 1.0, "positive": 0.0} for _ in texts]
        classes = list(self.pipeline.classes_)
        return [dict(zip(classes, map(float, row), strict=True)) for row in self.pipeline.predict_proba(list(texts))]

    def analyze(self, text: str) -> Sentiment:
        lex, hits = lexicon_score(text)
        proba = self.model_proba([text])[0]
        # PhraseBank is out-of-genre for chat, so its vote is damped.
        model_neg = proba.get("negative", 0.0) * 0.7
        negativity = max(lex, model_neg)
        if negativity >= 0.4:
            label = "negative"
        elif proba.get("positive", 0.0) > 0.6 and lex == 0:
            label = "positive"
        else:
            label = "neutral"
        return Sentiment(label, negativity, hits, proba.get("negative", 0.0))

    def save(self, path) -> None:
        import joblib

        joblib.dump({"pipeline": self.pipeline}, path)

    @classmethod
    def load(cls, path) -> SentimentAnalyzer:
        import joblib

        return cls(joblib.load(path)["pipeline"])
