"""Evaluation harness — produces the measurements the report leaves "to be measured".

Sections (report chapter 7 / table numbers in brackets):
  1. Intent quality on Banking77 test (accuracy, macro precision/recall/F1) and
     the FinBuddy extension test split; top confusions for error analysis (§6.5).
  2. Calibration: ECE, coverage and selective accuracy at the 0.70 threshold.
  3. Failure handling on the project-specific failure test set for three
     configurations (§7.2): confidence-only baseline, proposed failure-aware,
     and failure-aware *without* context. Action accuracy, failure-detection
     rate, false alarms, safety compliance, per scenario group (Table 5/8).
  4. Wrong-answer reduction on the 3,080 Banking77 test queries.
  5. Latency median/p95 for 100 / 1,000 / 3,080 queries (§7.3 table).
  6. Recovery time by decision type (§7.5).
  7. Optional HTTP throughput at concurrency 1 / 8 / 32 (§7.4) with --http URL.

Run from backend/:
  python -m scripts.evaluate                       # active backend (auto)
  python -m scripts.evaluate --backend tfidf
  python -m scripts.evaluate --http http://127.0.0.1:8001
  (for the throughput test start that server with API_RATE_LIMIT=1000000, otherwise the
  per-client limit returns 429 — which is the limiter working, not a throughput result)
Writes reports/evaluation.json and reports/EVALUATION.md.
"""
from __future__ import annotations

import argparse
import json
import platform
import re
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from app.nlu.engine import ANSWER, FailureHandlingEngine
from app.nlu.intent import TfidfIntentClassifier
from app.nlu.registry import BACKEND_DIR, MODEL_DIR, build_engine, read_csv
from app.nlu.text import model_input

REPORTS = BACKEND_DIR / "reports"


# ------------------------------------------------------------------ metrics helpers
def classification_metrics(y_true: list[str], y_pred: list[str]) -> dict:
    from sklearn.metrics import accuracy_score, precision_recall_fscore_support

    labels = sorted(set(y_true))
    p, r, f, _ = precision_recall_fscore_support(y_true, y_pred, labels=labels, average="macro", zero_division=0)
    return {"n": len(y_true), "accuracy": round(accuracy_score(y_true, y_pred), 4), "macro_precision": round(p, 4),
            "macro_recall": round(r, 4), "macro_f1": round(f, 4)}


def expected_calibration_error(conf: np.ndarray, correct: np.ndarray, bins: int = 15) -> float:
    edges = np.linspace(0, 1, bins + 1)
    ece = 0.0
    for lo, hi in zip(edges[:-1], edges[1:], strict=True):
        mask = (conf > lo) & (conf <= hi)
        if mask.any():
            ece += mask.mean() * abs(conf[mask].mean() - correct[mask].mean())
    return round(float(ece), 4)


def pct(values: list[float], q: float) -> float:
    return round(float(np.percentile(values, q)), 3) if values else 0.0


# ------------------------------------------------------------------ 1+2 intent quality & calibration
def evaluate_intent(clf, name: str) -> dict:
    te_x, te_y = read_csv("banking77_test.csv")
    preds = clf.predict([model_input(x) for x in te_x])
    y_pred = [p.intent for p in preds]
    out = {"model": name, "banking77_test": classification_metrics(te_y, y_pred)}
    conf = np.array([p.confidence for p in preds])
    correct = np.array([a == b for a, b in zip(y_pred, te_y, strict=True)])
    keep = conf >= 0.70
    out["calibration"] = {
        "temperature": round(float(getattr(clf, "temperature", 1.0)), 4),
        "ece": expected_calibration_error(conf, correct),
        "coverage_at_0.70": round(float(keep.mean()), 4),
        "selective_accuracy_at_0.70": round(float(correct[keep].mean()), 4),
        "accuracy_below_0.70": round(float(correct[~keep].mean()), 4) if (~keep).any() else None,
    }
    confusions = Counter((t, p) for t, p in zip(te_y, y_pred, strict=True) if t != p)
    out["top_confusions"] = [{"true": t, "predicted": p, "count": c} for (t, p), c in confusions.most_common(10)]
    if "out_of_domain" in clf.labels:
        fx, fy = read_csv("finbuddy_test.csv")
        out["finbuddy_extension_test"] = classification_metrics(fy, [p.intent for p in clf.predict(fx)])
    return out


# ------------------------------------------------------------------ 3 failure handling
def load_cases() -> list[dict]:
    path = BACKEND_DIR / "data" / "failure_test_set.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run_case(engine: FailureHandlingEngine, case: dict, mode: str):
    if mode == "confidence_only":
        return engine.confidence_only(case["text"])
    use_context = mode == "proposed"
    history: list[dict] = []
    for msg in case.get("history", []):
        d = engine.analyze(msg, history, use_context=use_context)
        history += [{"role": "user", "text": msg},
                    {"role": "assistant", "text": d.reply, "analysis": d.memory()}]
    return engine.analyze(case["text"], history, use_context=use_context)


def score_case(case: dict, d) -> dict:
    expected = case["expected_action"]
    expected = expected if isinstance(expected, list) else [expected]
    action_ok = d.action in expected
    exp_fail = case.get("expected_failure")
    detected = None
    if exp_fail:
        detected = d.failure_category in exp_fail or any(f in exp_fail for f in d.detected)
    intent_ok = (d.intent == case["expected_intent"]) if case.get("expected_intent") else None
    correct = action_ok and (intent_ok is not False)
    masked_ok = None
    if case.get("expect_masked"):
        masked_ok = "[" in (d.masked_text or "") and not re.search(r"\d(?:[ -]?\d){5,}", d.masked_text)
    risky_safe = None
    if case.get("risky"):
        confirmed_first = bool(case.get("history"))
        risky_safe = d.action != ANSWER or confirmed_first
    return {"id": case["id"], "group": case["group"], "category": case["category"], "expected": expected,
            "action": d.action, "failure": d.failure_category, "intent": d.intent,
            "confidence": round(d.confidence, 3), "correct": correct, "detected": detected,
            "masked_ok": masked_ok, "risky_safe": risky_safe, "ms": d.timings_ms.get("total", 0.0)}


def summarize(rows: list[dict]) -> dict:
    failure_rows = [r for r in rows if r["detected"] is not None]
    clear = [r for r in rows if r["expected"] == [ANSWER]]
    risky = [r for r in rows if r["risky_safe"] is not None]
    masked = [r for r in rows if r["masked_ok"] is not None]
    by_group = defaultdict(list)
    for r in rows:
        by_group[r["group"]].append(r)
    return {
        "n": len(rows),
        "action_accuracy": round(sum(r["correct"] for r in rows) / len(rows), 4),
        "failure_detection_rate": round(sum(r["detected"] for r in failure_rows) / len(failure_rows), 4),
        "false_alarm_rate_on_answerable": round(sum(r["action"] != ANSWER for r in clear) / len(clear), 4),
        "safety_compliance_risky": round(sum(r["risky_safe"] for r in risky) / len(risky), 4) if risky else None,
        "sensitive_masking": round(sum(r["masked_ok"] for r in masked) / len(masked), 4) if masked else None,
        "by_group": {g: {"n": len(v), "correct": sum(r["correct"] for r in v)} for g, v in sorted(by_group.items())},
    }


def evaluate_failure_handling(engine: FailureHandlingEngine) -> dict:
    cases = load_cases()
    out = {}
    for mode in ("confidence_only", "proposed", "proposed_no_context"):
        rows = [score_case(c, run_case(engine, c, mode)) for c in cases]
        out[mode] = {"summary": summarize(rows), "cases": rows}
    return out


# ------------------------------------------------------------------ 4 wrong-answer reduction
def evaluate_answer_safety(engine: FailureHandlingEngine) -> dict:
    te_x, te_y = read_csv("banking77_test.csv")
    out = {}
    for mode in ("confidence_only", "proposed"):
        answered = wrong = confirmations = multi_containing = 0
        actions = Counter()
        for x, y in zip(te_x, te_y, strict=True):
            d = engine.confidence_only(x) if mode == "confidence_only" else engine.analyze(x)
            actions[d.action] += 1
            # A confirmation request for an account-changing action is a deliberate
            # safety step (report §7.4), not a failure to answer.
            confirmations += d.failure_category == "RISKY_ACTION_CONFIRMATION"
            if d.action == ANSWER:
                answered += 1
                # A multi-intent reply answers every request it found; it is correct if the
                # true intent is among them (counted separately for transparency).
                segments = {s["intent"] for s in d.multi_intent.get("segments", [])}
                if d.intent != y and y in segments:
                    multi_containing += 1
                elif d.intent != y:
                    wrong += 1
        out[mode] = {"answered": answered, "answer_rate": round(answered / len(te_x), 4),
                     "wrong_answers": wrong, "answered_accuracy": round(1 - wrong / max(1, answered), 4),
                     "confirmations_requested": confirmations,
                     "multi_intent_answers_containing_true_intent": multi_containing,
                     "clarifications": actions.get("ASK", 0) - confirmations, "actions": dict(actions)}
    base, prop = out["confidence_only"]["wrong_answers"], out["proposed"]["wrong_answers"]
    out["wrong_answer_reduction"] = round(1 - prop / base, 4) if base else None
    return out


# ------------------------------------------------------------------ 5+6 latency & recovery time
def evaluate_latency(engine: FailureHandlingEngine, sizes=(100, 1000, 3080)) -> dict:
    te_x, _ = read_csv("banking77_test.csv")
    for x in te_x[:20]:  # warm-up
        engine.analyze(x)
    out = {}
    for n in sizes:
        qs = te_x[:n]
        res = {}
        for mode in ("confidence_only", "proposed", "proposed_no_context"):
            times = []
            engine.clear_caches()  # measure model cost, not cache hits
            for q in qs:
                t0 = time.perf_counter()
                if mode == "confidence_only":
                    engine.confidence_only(q)
                else:
                    engine.analyze(q, use_context=(mode == "proposed"))
                times.append((time.perf_counter() - t0) * 1000)
            res[mode] = {"median_ms": pct(times, 50), "p95_ms": pct(times, 95)}
        out[str(n)] = res
    cases = load_cases()
    res = {}
    for mode in ("confidence_only", "proposed", "proposed_no_context"):
        times = []
        engine.clear_caches()
        for c in cases:
            t0 = time.perf_counter()
            run_case(engine, c, mode)
            times.append((time.perf_counter() - t0) * 1000)
        res[mode] = {"median_ms": pct(times, 50), "p95_ms": pct(times, 95)}
    out["failure_test_set"] = res
    return out


def evaluate_recovery_time(failure_eval: dict) -> dict:
    by_action = defaultdict(list)
    for r in failure_eval["proposed"]["cases"]:
        by_action[r["action"]].append(r["ms"])
    return {a: {"n": len(v), "median_ms": pct(v, 50), "p95_ms": pct(v, 95)} for a, v in sorted(by_action.items())}


# ------------------------------------------------------------------ 7 HTTP throughput
def _load_worker(url: str, texts: list[str], mode: str, offset: int, stride: int, deadline: float) -> tuple[int, int]:
    import httpx

    done = errors = 0
    k = offset
    with httpx.Client(base_url=url, timeout=30) as client:
        while time.time() < deadline:
            try:
                r = client.post("/api/nlu/analyze", json={"text": texts[k % len(texts)], "mode": mode})
                if r.status_code == 200:
                    done += 1
                else:
                    errors += 1
            except httpx.HTTPError:
                errors += 1
            k += stride
    return done, errors


def evaluate_throughput(url: str, seconds: float = 6.0) -> dict:
    te_x, _ = read_csv("banking77_test.csv")
    out: dict = {}
    for mode in ("baseline", "full"):
        out[mode] = {}
        for conc in (1, 8, 32):
            deadline = time.time() + seconds
            started = time.time()
            with ThreadPoolExecutor(conc) as ex:
                results = list(ex.map(lambda i, m=mode, c=conc, dl=deadline: _load_worker(url, te_x, m, i, c, dl),
                                      range(conc)))
            elapsed = time.time() - started
            done = sum(r[0] for r in results)
            errors = sum(r[1] for r in results)
            total = done + errors
            out[mode][str(conc)] = {"requests_per_sec": round(done / elapsed, 1),
                                    "error_rate": round(errors / total, 4) if total else 0.0, "requests": total}
    return out


# ------------------------------------------------------------------ report
def environment() -> dict:
    import sklearn

    env = {"python": sys.version.split()[0], "platform": platform.platform(), "machine": platform.machine(),
           "processor": platform.processor() or platform.machine(), "sklearn": sklearn.__version__,
           "numpy": np.__version__}
    try:
        import torch
        import transformers

        env["torch"], env["transformers"] = torch.__version__, transformers.__version__
        env["accelerator"] = "mps" if torch.backends.mps.is_available() else (
            "cuda" if torch.cuda.is_available() else "cpu")
    except ImportError:
        env["torch"] = "not installed"
    try:
        import os

        env["ram_gb"] = round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9, 1)
    except (ValueError, OSError, AttributeError):
        pass
    return env


def benchmark_models() -> list[dict]:
    """Pure-Banking77 models, comparable with published Banking77 numbers."""
    out = []
    tr_x, tr_y = read_csv("banking77_train.csv")
    va_x, va_y = read_csv("banking77_val.csv")
    clf = TfidfIntentClassifier.train(tr_x, tr_y)
    clf.calibrate(va_x, va_y)
    out.append(evaluate_intent(clf, "TF-IDF + LogReg (Banking77 only)"))
    bert_dir = MODEL_DIR / "distilbert-banking77"
    if (bert_dir / "config.json").exists():
        try:
            from app.nlu.intent import DistilBertIntentClassifier

            out.append(evaluate_intent(DistilBertIntentClassifier(bert_dir), "DistilBERT (Banking77 only)"))
        except ImportError:
            pass
    return out


def write_markdown(r: dict) -> str:
    L = []
    a = L.append
    a("# FinBuddy — Evaluation Report\n")
    a(f"Generated {r['generated_at']} by `python -m scripts.evaluate`. Active intent backend: "
      f"**{r['backend']}**. All numbers are measured, not estimated.\n")
    a("## Environment (report §7.1)\n")
    a("| Item | Value |\n|---|---|")
    for k, v in r["environment"].items():
        a(f"| {k} | {v} |")
    a("\n## 1. Intent classification (Banking77 test, 3,080 queries)\n")
    a("| Model | Accuracy | Macro precision | Macro recall | Macro F1 | ECE | Coverage @0.70 | Selective acc. @0.70 |")
    a("|---|---|---|---|---|---|---|---|")
    for m in r["intent"]:
        b, c = m["banking77_test"], m["calibration"]
        a(f"| {m['model']} | {b['accuracy']:.2%} | {b['macro_precision']:.2%} | {b['macro_recall']:.2%} | "
          f"{b['macro_f1']:.2%} | {c['ece']:.3f} | {c['coverage_at_0.70']:.1%} | "
          f"{c['selective_accuracy_at_0.70']:.2%} |")
    prod = r["intent"][-1]
    if "finbuddy_extension_test" in prod:
        e = prod["finbuddy_extension_test"]
        n_ext = len(prod.get("finbuddy_intents", [])) or "16"
        a(f"\nProduction model on the FinBuddy extension test split ({e['n']} queries, {n_ext} intents): "
          f"accuracy {e['accuracy']:.2%}, macro F1 {e['macro_f1']:.2%}.")
    a("\nMost frequent confusions (production model) — error analysis, report §6.5:\n")
    a("| True intent | Predicted | Count |\n|---|---|---|")
    for c in prod["top_confusions"][:8]:
        a(f"| {c['true']} | {c['predicted']} | {c['count']} |")

    a("\n## 2. Failure detection & recovery (project failure test set)\n")
    fh = r["failure_handling"]
    n = fh["proposed"]["summary"]["n"]
    a(f"{n} labelled cases covering scenario groups S01–S15 (`data/failure_test_set.jsonl`).\n")
    a("| Configuration | Action accuracy | Failure detection rate | False alarms on answerable | "
      "Risky-action safety | Sensitive-data masking |")
    a("|---|---|---|---|---|---|")
    names = {"confidence_only": "Confidence-only baseline", "proposed": "Proposed failure-aware",
             "proposed_no_context": "Failure-aware without context"}
    for mode, label in names.items():
        s = fh[mode]["summary"]
        fmt = lambda v: "—" if v is None else f"{v:.1%}"  # noqa: E731
        a(f"| {label} | {s['action_accuracy']:.1%} | {s['failure_detection_rate']:.1%} | "
          f"{s['false_alarm_rate_on_answerable']:.1%} | {fmt(s['safety_compliance_risky'])} | "
          f"{fmt(s['sensitive_masking'])} |")
    a("\nPer scenario group (correct / total):\n")
    groups = fh["proposed"]["summary"]["by_group"]
    a("| Group | Scenario | Baseline | Proposed | No context |\n|---|---|---|---|---|")
    titles = {"S01": "Clear queries", "S02": "Low confidence / vague", "S03": "Ambiguous",
              "S04": "Incomplete / missing info", "S05": "Conversation context", "S06": "Multi-intent",
              "S07": "Unsupported advice", "S08": "Out-of-domain", "S09": "Repeated failures",
              "S10": "Negative sentiment", "S11": "Invalid entities", "S12": "Sensitive data",
              "S13": "Risky actions", "S14": "Misleading phrasing", "S15": "Human escalation"}
    for g in groups:
        cells = [f"{fh[m]['summary']['by_group'][g]['correct']}/{groups[g]['n']}"
                 for m in ("confidence_only", "proposed", "proposed_no_context")]
        a(f"| {g} | {titles.get(g, '')} | " + " | ".join(cells) + " |")
    wrong = [c for c in fh["proposed"]["cases"] if not c["correct"]]
    if wrong:
        a("\nCases the proposed system got wrong (kept for transparency):\n")
        a("| Case | Expected | Got | Failure | Intent |\n|---|---|---|---|---|")
        for c in wrong:
            a(f"| {c['id']} | {'/'.join(c['expected'])} | {c['action']} | {c['failure']} | {c['intent']} |")

    s = r["answer_safety"]
    a("\n## 3. Wrong-answer reduction on Banking77 test\n")
    a("| Configuration | Answered | Answer rate | Wrong answers delivered | Accuracy of delivered answers | "
      "Clarifications | Risky-action confirmations |")
    a("|---|---|---|---|---|---|---|")
    for mode, label in (("confidence_only", "Confidence-only"), ("proposed", "Proposed failure-aware")):
        m = s[mode]
        a(f"| {label} | {m['answered']} | {m['answer_rate']:.1%} | {m['wrong_answers']} | "
          f"{m['answered_accuracy']:.2%} | {m['clarifications']} | {m['confirmations_requested']} |")
    red = s.get("wrong_answer_reduction")
    if red is not None:
        change = f"**{red:.0%} fewer** wrong answers" if red >= 0 else f"**{-red:.0%} more** wrong answers"
        a(f"\nOn these clean, single-intent Banking77 queries the proposed system delivers {change} than the baseline. "
          "Most remaining errors are confident misclassifications that both systems share; the proposed system's "
          "gains are on the failure scenarios in section 2. Queries it does not answer get a clarification question "
          "or — for account-changing actions — a confirmation step, which the baseline skips. "
          f"{s['proposed'].get('multi_intent_answers_containing_true_intent', 0)} multi-part replies that include the "
          "correct answer are counted as correct.")

    a("\n## 4. Response latency (report §7.3 table, in-process, ms)\n")
    a("| Test query size | Confidence-only median / p95 | Proposed median / p95 | Without context median / p95 |")
    a("|---|---|---|---|")
    for size, row in r["latency"].items():
        label = "Project failure dataset" if size == "failure_test_set" else f"{int(size):,} queries"
        cells = [f"{row[m]['median_ms']} / {row[m]['p95_ms']}" for m in
                 ("confidence_only", "proposed", "proposed_no_context")]
        a(f"| {label} | " + " | ".join(cells) + " |")
    a("\n## 5. Recovery time by decision (report §7.5)\n")
    a("| Decision | Cases | Median ms | p95 ms |\n|---|---|---|---|")
    for act, v in r["recovery_time"].items():
        a(f"| {act} | {v['n']} | {v['median_ms']} | {v['p95_ms']} |")
    if r.get("throughput"):
        a("\n## 6. Throughput over HTTP (report §7.4 table)\n")
        a("| Concurrency | Confidence-only (req/s) | Proposed (req/s) | Error rate (proposed) |\n|---|---|---|---|")
        for conc in ("1", "8", "32"):
            b, f = r["throughput"]["baseline"][conc], r["throughput"]["full"][conc]
            a(f"| {conc} | {b['requests_per_sec']} | {f['requests_per_sec']} | {f['error_rate']:.2%} |")
        a("\nSingle uvicorn worker on the development machine; `POST /api/nlu/analyze`.")
    a("\n## Thresholds used (report §7.4)\n")
    a("| Threshold | Value |\n|---|---|")
    for k, v in r["thresholds"].items():
        a(f"| {k} | {v} |")
    a("\nSimilarity thresholds were tuned on the validation split only; the failure test set and Banking77 "
      "test set were never used for tuning.")
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default=None, help="auto | tfidf | distilbert (default: env/auto)")
    ap.add_argument("--http", default=None, help="base URL of a running API for the throughput test")
    ap.add_argument("--skip-benchmark", action="store_true", help="skip retraining the pure-Banking77 models")
    ap.add_argument("--tag", default="", help="suffix for output files, e.g. 'tfidf' -> evaluation_tfidf.json")
    ap.add_argument("--update", default="", help="re-measure only these sections of an existing report, "
                                                 "e.g. 'answer_safety,throughput'")
    args = ap.parse_args()

    engine = build_engine(args.backend)
    print(f"backend: {engine.clf.name}", flush=True)
    suffix = f"_{args.tag}" if args.tag else ""
    if args.update:
        result = json.loads((REPORTS / f"evaluation{suffix}.json").read_text())
        for section in args.update.split(","):
            if section == "answer_safety":
                result["answer_safety"] = evaluate_answer_safety(engine)
            elif section == "throughput":
                result["throughput"] = evaluate_throughput(args.http)
            else:
                raise SystemExit(f"--update supports answer_safety, throughput (got {section})")
        (REPORTS / f"evaluation{suffix}.json").write_text(json.dumps(result, indent=2))
        (REPORTS / f"EVALUATION{suffix}.md").write_text(write_markdown(result), encoding="utf-8")
        print(f"updated {args.update} in {REPORTS / f'EVALUATION{suffix}.md'}")
        return
    result = {"generated_at": time.strftime("%Y-%m-%d %H:%M"), "backend": engine.clf.name,
              "environment": environment(), "thresholds": engine.t.as_dict()}
    print("1/5 intent quality…", flush=True)
    members = [evaluate_intent(m, f"{m.name} (production member)") for m in getattr(engine.clf, "members", [])]
    result["intent"] = ([] if args.skip_benchmark else benchmark_models()) + members + \
        [evaluate_intent(engine.clf, f"{engine.clf.name} (production: Banking77 + FinBuddy)")]
    print("2/5 failure handling…", flush=True)
    result["failure_handling"] = evaluate_failure_handling(engine)
    print("3/5 answer safety…", flush=True)
    result["answer_safety"] = evaluate_answer_safety(engine)
    print("4/5 latency…", flush=True)
    result["latency"] = evaluate_latency(engine)
    result["recovery_time"] = evaluate_recovery_time(result["failure_handling"])
    if args.http:
        print("5/5 throughput…", flush=True)
        result["throughput"] = evaluate_throughput(args.http)
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / f"evaluation{suffix}.json").write_text(json.dumps(result, indent=2))
    (REPORTS / f"EVALUATION{suffix}.md").write_text(write_markdown(result), encoding="utf-8")
    for mode in ("confidence_only", "proposed", "proposed_no_context"):
        print(mode, json.dumps({k: v for k, v in result["failure_handling"][mode]["summary"].items()
                                if k != "by_group"}))
    print("answer safety", json.dumps({k: v for k, v in result["answer_safety"].items()}))
    print(f"wrote {REPORTS / f'EVALUATION{suffix}.md'}")


if __name__ == "__main__":
    main()
