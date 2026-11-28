"""Fine-tune DistilBERT on Banking77 — the report's proposed intent model (§5.3).

Configuration follows the report: WordPiece tokenizer, max sequence length 64,
3–5 epochs. Uses Apple-silicon MPS or CUDA when available, otherwise CPU.

Optional: requires `pip install -r requirements-ml.txt`. The app works without
this model (it falls back to the TF-IDF classifier).

Run from backend/:
  python -m scripts.train_distilbert --dataset banking77   # pure benchmark  -> models/distilbert-banking77/
  python -m scripts.train_distilbert --dataset finbuddy    # production model -> models/distilbert-finbuddy/
(The finbuddy dataset = Banking77 + the project-specific extension intents.)
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import time
from pathlib import Path

import numpy as np

BACKEND = Path(__file__).resolve().parents[1]
DATA = BACKEND / "data"
MODELS = BACKEND / "models"
DATASETS = {
    # name: (train csv, validation csv, output dir)
    "banking77": ("banking77_train.csv", "banking77_val.csv", "distilbert-banking77"),
    "finbuddy": ("intent_train.csv", "intent_val.csv", "distilbert-finbuddy"),
}
CHECKPOINT = "distilbert-base-uncased"


def _read(name: str) -> tuple[list[str], list[str]]:
    with (DATA / name).open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return [r["text"] for r in rows], [r["intent"] for r in rows]


def main() -> None:
    import torch
    from torch.utils.data import DataLoader
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", choices=sorted(DATASETS), default="finbuddy")
    ap.add_argument("--epochs", type=int, default=6)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=5e-5)
    ap.add_argument("--max-length", type=int, default=64)
    ap.add_argument("--seed", type=int, default=13)
    args = ap.parse_args()

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = ("mps" if torch.backends.mps.is_available()
              else "cuda" if torch.cuda.is_available() else "cpu")
    print(f"device={device}")

    train_csv, val_csv, out_name = DATASETS[args.dataset]
    out_dir = MODELS / out_name
    tr_x, tr_y = _read(train_csv)
    va_x, va_y = _read(val_csv)
    te_x, te_y = _read("banking77_test.csv")
    labels = sorted(set(tr_y))
    l2i = {lab: i for i, lab in enumerate(labels)}

    tok = AutoTokenizer.from_pretrained(CHECKPOINT)
    model = AutoModelForSequenceClassification.from_pretrained(
        CHECKPOINT, num_labels=len(labels),
        id2label=dict(enumerate(labels)), label2id=l2i).to(device)

    def batches(xs, ys, shuffle):
        idx = list(range(len(xs)))
        loader = DataLoader(idx, batch_size=args.batch_size, shuffle=shuffle)
        for b in loader:
            b = b.tolist()
            enc = tok([xs[i] for i in b], padding=True, truncation=True,
                      max_length=args.max_length, return_tensors="pt")
            enc = {k: v.to(device) for k, v in enc.items()}
            yield enc, torch.tensor([l2i[ys[i]] for i in b], device=device)

    def logits_for(xs):
        model.eval()
        out = []
        with torch.inference_mode():
            for i in range(0, len(xs), 128):
                enc = tok(xs[i:i + 128], padding=True, truncation=True,
                          max_length=args.max_length, return_tensors="pt")
                enc = {k: v.to(device) for k, v in enc.items()}
                out.append(model(**enc).logits.float().cpu().numpy())
        return np.concatenate(out)

    steps = args.epochs * ((len(tr_x) + args.batch_size - 1) // args.batch_size)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    sched = get_linear_schedule_with_warmup(opt, int(0.06 * steps), steps)
    started = time.time()
    for epoch in range(args.epochs):
        model.train()
        total, n = 0.0, 0
        for enc, y in batches(tr_x, tr_y, shuffle=True):
            loss = model(**enc, labels=y).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad()
            total += loss.item()
            n += 1
        va_acc = float((logits_for(va_x).argmax(1) == np.array([l2i[y] for y in va_y])).mean())
        print(f"epoch {epoch + 1}/{args.epochs} loss={total / n:.4f} val_acc={va_acc:.4f} "
              f"elapsed={time.time() - started:.0f}s", flush=True)

    model.to("cpu")
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out_dir)
    tok.save_pretrained(out_dir)

    # Temperature calibration on validation, then honest test metrics.
    from app.nlu.intent import fit_temperature

    model.to(device)
    temp = fit_temperature(logits_for(va_x), np.array([l2i[y] for y in va_y]))
    # Banking77 test labels are a subset of both label spaces, so this is comparable.
    te_pred = logits_for(te_x).argmax(1)
    test_acc = float((te_pred == np.array([l2i[y] for y in te_y])).mean())
    (out_dir / "calibration.json").write_text(json.dumps({"temperature": temp}))
    (out_dir / "metrics.json").write_text(json.dumps({
        "checkpoint": CHECKPOINT, "dataset": args.dataset, "epochs": args.epochs, "batch_size": args.batch_size,
        "lr": args.lr, "max_length": args.max_length, "seed": args.seed, "device": device,
        "train_seconds": round(time.time() - started, 1), "temperature": temp,
        "test_accuracy": test_acc, "train_size": len(tr_x), "val_size": len(va_x),
        "test_size": len(te_x)}, indent=2))
    print(f"saved to {out_dir}  test_acc={test_acc:.4f}  temperature={temp:.3f}")


if __name__ == "__main__":
    main()
