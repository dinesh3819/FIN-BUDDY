"""Prepare the datasets used by the failure-handling NLU pipeline.

Inputs (downloaded into data/raw/ by `--download`, or already present):
  * Banking77 (PolyAI, CC-BY-4.0) — 10,003 train / 3,080 test, 77 intents.
  * Financial PhraseBank (Malo et al. 2014, CC-BY-NC-SA-4.0) — ~4,840 sentences.

Outputs (data/):
  * banking77_train.csv / banking77_val.csv  — deterministic stratified 90/10 split
    of the official training set. The validation split is used ONLY for
    temperature calibration and threshold tuning, never for training.
  * banking77_test.csv                       — the official test set, untouched.
  * phrasebank_{train,validation,test}.csv
  * data_manifest.json                        — counts, sources, licences, leakage report.

Run from backend/:  python -m scripts.prepare_data [--download]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sys
import urllib.request
from collections import defaultdict
from datetime import date
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
DATA = BACKEND / "data"
RAW = DATA / "raw"

B77_URL = "https://raw.githubusercontent.com/PolyAI-LDN/task-specific-datasets/master/banking_data/{}"
PB_URL = "https://huggingface.co/datasets/lmassaron/FinancialPhraseBank/resolve/main/data/{}-00000-of-00001.parquet"
VAL_FRACTION = 0.10
SEED = 13


def _download(url: str, dest: Path) -> None:
    print(f"  downloading {url}")
    with urllib.request.urlopen(url, timeout=60) as resp:  # noqa: S310 - fixed https URLs
        dest.write_bytes(resp.read())


def download() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for split in ("train", "test"):
        _download(B77_URL.format(f"{split}.csv"), RAW / f"banking77_{split}.csv")
    _download(B77_URL.format("categories.json"), RAW / "banking77_categories.json")
    for split in ("train", "validation", "test"):
        _download(PB_URL.format(split), RAW / f"pb_{split}.parquet")


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def _read_b77(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        return [{"text": r["text"].strip(), "intent": r["category"].strip()} for r in csv.DictReader(fh)]


def _write(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def prepare() -> dict:
    train_full = _read_b77(RAW / "banking77_train.csv")
    test = _read_b77(RAW / "banking77_test.csv")

    # --- leakage check: exact (normalised) duplicates between train and test
    train_keys = {_norm(r["text"]) for r in train_full}
    overlap = [r for r in test if _norm(r["text"]) in train_keys]
    # De-duplicate within train and remove any train row that also appears in test.
    test_keys = {_norm(r["text"]) for r in test}
    seen: set[str] = set()
    train_clean = []
    for r in train_full:
        k = _norm(r["text"])
        if k in seen or k in test_keys:
            continue
        seen.add(k)
        train_clean.append(r)

    # --- deterministic stratified train/validation split
    by_intent: dict[str, list[dict]] = defaultdict(list)
    for r in train_clean:
        by_intent[r["intent"]].append(r)
    rng = random.Random(SEED)
    train, val = [], []
    for intent in sorted(by_intent):
        rows = by_intent[intent][:]
        rng.shuffle(rows)
        n_val = max(1, round(len(rows) * VAL_FRACTION))
        val.extend(rows[:n_val])
        train.extend(rows[n_val:])

    _write(DATA / "banking77_train.csv", train, ["text", "intent"])
    _write(DATA / "banking77_val.csv", val, ["text", "intent"])
    _write(DATA / "banking77_test.csv", test, ["text", "intent"])

    pb_counts = {}
    try:
        import pandas as pd  # only needed to read the parquet release

        for split in ("train", "validation", "test"):
            df = pd.read_parquet(RAW / f"pb_{split}.parquet")
            rows = [{"text": s.strip(), "sentiment": lab}
                    for s, lab in zip(df["sentence"], df["sentiment"], strict=True)]
            _write(DATA / f"phrasebank_{split}.csv", rows, ["text", "sentiment"])
            pb_counts[split] = len(rows)
    except ImportError:
        print("  pandas/pyarrow not installed — skipping PhraseBank conversion", file=sys.stderr)

    ext = prepare_extension(rng=random.Random(SEED), b77_keys=train_keys | test_keys)
    # Production intent space = Banking77 + FinBuddy extension.
    _write(DATA / "intent_train.csv", train + ext["train"], ["text", "intent"])
    _write(DATA / "intent_val.csv", val + ext["validation"], ["text", "intent"])

    manifest = {
        "prepared_on": date.today().isoformat(),
        "finbuddy_extension": {
            "source": "data/finbuddy_intents.json (project-specific, written by the team)",
            "intents": ext["intents"],
            "split": {k: len(ext[k]) for k in ("train", "validation", "test")},
            "dropped_overlapping_banking77": ext["dropped"],
        },
        "banking77": {
            "source": "https://github.com/PolyAI-LDN/task-specific-datasets (Casanueva et al., 2020)",
            "licence": "CC-BY-4.0",
            "official_train": len(train_full),
            "official_test": len(test),
            "intents": len(by_intent),
            "train_after_dedup": len(train_clean),
            "removed_duplicates_or_test_overlap": len(train_full) - len(train_clean),
            "exact_train_test_overlap": len(overlap),
            "split": {"train": len(train), "validation": len(val), "test": len(test)},
            "validation_fraction": VAL_FRACTION,
            "seed": SEED,
            "sha256_16": {"train_raw": _sha(RAW / "banking77_train.csv"),
                          "test_raw": _sha(RAW / "banking77_test.csv")},
        },
        "financial_phrasebank": {
            "source": "https://huggingface.co/datasets/lmassaron/FinancialPhraseBank (Malo et al., 2014)",
            "licence": "CC-BY-NC-SA-4.0",
            "split": pb_counts,
            "total": sum(pb_counts.values()),
            "note": "Financial news sentences, not customer messages; used as a sentiment "
                    "starting point and combined with a customer-complaint lexicon.",
        },
    }
    (DATA / "data_manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def prepare_extension(rng: random.Random, b77_keys: set[str]) -> dict:
    """Split the project-specific intents 70/10/20 (per intent, deterministic)."""
    raw = json.loads((DATA / "finbuddy_intents.json").read_text(encoding="utf-8"))
    out: dict = {"train": [], "validation": [], "test": [], "intents": [], "dropped": 0}
    seen: set[str] = set()
    for intent in sorted(k for k in raw if not k.startswith("_")):
        rows = []
        for text in raw[intent]:
            key = _norm(text)
            if key in seen or key in b77_keys:
                out["dropped"] += 1
                continue
            seen.add(key)
            rows.append({"text": text, "intent": intent})
        rng.shuffle(rows)
        n_test = max(2, round(len(rows) * 0.2))
        n_val = max(1, round(len(rows) * 0.1))
        out["test"].extend(rows[:n_test])
        out["validation"].extend(rows[n_test:n_test + n_val])
        out["train"].extend(rows[n_test + n_val:])
        out["intents"].append(intent)
    for split in ("train", "validation", "test"):
        _write(DATA / f"finbuddy_{split}.csv", out[split], ["text", "intent"])
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--download", action="store_true", help="fetch raw datasets first")
    args = ap.parse_args()
    if args.download or not (RAW / "banking77_train.csv").exists():
        download()
    print(json.dumps(prepare(), indent=2))


if __name__ == "__main__":
    main()
