"""Train the lightweight NLU artifacts (TF-IDF intent model, PhraseBank sentiment
model, semantic index) and tune the similarity thresholds on the validation split.

Run from backend/:  python -m scripts.train_models
(The API also does this automatically on first start if models/ is empty.)
"""
import json
import logging

from app.nlu.registry import train_all

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    print(json.dumps(train_all(save=True)["meta"], indent=2))
