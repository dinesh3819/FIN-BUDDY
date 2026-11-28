"""Semantic similarity check (report §4.2 / REQ-F04).

The intent classifier says *which* intent is most likely; this module asks a
different question: does the query actually resemble the known examples of
that intent? A confident classifier can still be wrong on phrasing it never saw
(the report's core argument), and a low nearest-neighbour similarity is
independent evidence of a possible misunderstanding.

Two signals per query:
* `intent_similarity`: max cosine similarity to training examples of the
  predicted intent ("matches the expected meaning");
* `domain_similarity`: max cosine similarity to any in-domain example
  (used by the domain-scope / out-of-domain check).

Encoder: TF-IDF (word 1-2 grams + char 3-5 grams, L2-normalised), so the
cosine is a dot product over a sparse matrix: sub-millisecond per query.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SimilarityResult:
    intent_similarity: float
    domain_similarity: float
    nearest_example: str
    nearest_intent: str

    def as_dict(self) -> dict:
        return {"intent_similarity": round(self.intent_similarity, 3),
                "domain_similarity": round(self.domain_similarity, 3),
                "nearest_example": self.nearest_example, "nearest_intent": self.nearest_intent}


class SemanticIndex:
    name = "tfidf-cosine-knn"

    def __init__(self, vectorizer, matrix, texts: list[str], intents: list[str]):
        self.vectorizer = vectorizer
        self.matrix = matrix                  # (n_examples, n_features), rows L2-normalised
        self.texts = texts
        self.intents = intents
        rows: dict[str, list[int]] = defaultdict(list)
        for i, intent in enumerate(intents):
            rows[intent].append(i)
        self._rows = {k: np.array(v) for k, v in rows.items()}
        self._in_domain = np.array([i for i, it in enumerate(intents) if it != "out_of_domain"])

    @classmethod
    def build(cls, texts: Sequence[str], intents: Sequence[str]) -> SemanticIndex:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.pipeline import FeatureUnion, Pipeline
        from sklearn.preprocessing import Normalizer

        vec = Pipeline([
            ("union", FeatureUnion([
                ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
                ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2)),
            ])),
            ("l2", Normalizer()),
        ])
        matrix = vec.fit_transform(list(texts)).tocsr()
        return cls(vec, matrix, list(texts), list(intents))

    def query(self, text: str, intent: str) -> SimilarityResult:
        v = self.vectorizer.transform([text])
        sims = np.asarray((self.matrix @ v.T).todense()).ravel()
        rows = self._rows.get(intent)
        intent_sim = float(sims[rows].max()) if rows is not None and len(rows) else 0.0
        dom = self._in_domain
        best = int(dom[np.argmax(sims[dom])]) if len(dom) else int(np.argmax(sims))
        return SimilarityResult(intent_sim, float(sims[best]), self.texts[best], self.intents[best])

    def save(self, path) -> None:
        import joblib

        joblib.dump({"vectorizer": self.vectorizer, "matrix": self.matrix,
                     "texts": self.texts, "intents": self.intents}, path)

    @classmethod
    def load(cls, path) -> SemanticIndex:
        import joblib

        b = joblib.load(path)
        return cls(b["vectorizer"], b["matrix"], b["texts"], b["intents"])
