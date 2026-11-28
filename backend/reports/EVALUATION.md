# FinBuddy — Evaluation Report

Generated 2026-11-27 23:23 by `python -m scripts.evaluate`. Active intent backend: **ensemble(tfidf-logreg+distilbert:distilbert-finbuddy)**. All numbers are measured, not estimated.

## Environment (report §7.1)

| Item | Value |
|---|---|
| python | 3.12.12 |
| platform | macOS-26.5.2-arm64-arm-64bit |
| machine | arm64 |
| processor | arm |
| sklearn | 1.7.2 |
| numpy | 2.5.5 |
| torch | 2.15.0 |
| transformers | 5.24.1 |
| accelerator | mps |
| ram_gb | 17.2 |

## 1. Intent classification (Banking77 test, 3,080 queries)

| Model | Accuracy | Macro precision | Macro recall | Macro F1 | ECE | Coverage @0.70 | Selective acc. @0.70 |
|---|---|---|---|---|---|---|---|
| TF-IDF + LogReg (Banking77 only) | 91.75% | 92.08% | 91.75% | 91.77% | 0.014 | 89.3% | 96.47% |
| DistilBERT (Banking77 only) | 91.85% | 92.25% | 91.85% | 91.85% | 0.016 | 92.4% | 95.71% |
| tfidf-logreg (production member) | 91.62% | 92.00% | 91.62% | 91.66% | 0.015 | 89.2% | 96.36% |
| distilbert:distilbert-finbuddy (production member) | 92.79% | 93.16% | 92.79% | 92.82% | 0.014 | 93.8% | 95.95% |
| ensemble(tfidf-logreg+distilbert:distilbert-finbuddy) (production: Banking77 + FinBuddy) | 93.64% | 93.94% | 93.64% | 93.66% | 0.013 | 90.8% | 97.50% |

Production model on the FinBuddy extension test split (80 queries, 16 intents): accuracy 81.25%, macro F1 85.28%.

Most frequent confusions (production model) — error analysis, report §6.5:

| True intent | Predicted | Count |
|---|---|---|
| fiat_currency_support | exchange_via_app | 4 |
| verify_my_identity | why_verify_identity | 4 |
| card_arrival | card_delivery_estimate | 3 |
| card_delivery_estimate | card_arrival | 3 |
| top_up_reverted | top_up_failed | 3 |
| card_payment_not_recognised | compromised_card | 3 |
| why_verify_identity | verify_my_identity | 3 |
| topping_up_by_card | pending_top_up | 3 |

## 2. Failure detection & recovery (project failure test set)

95 labelled cases covering scenario groups S01–S15 (`data/failure_test_set.jsonl`).

| Configuration | Action accuracy | Failure detection rate | False alarms on answerable | Risky-action safety | Sensitive-data masking |
|---|---|---|---|---|---|
| Confidence-only baseline | 49.5% | 11.7% | 25.7% | 33.3% | 0.0% |
| Proposed failure-aware | 91.6% | 95.0% | 17.1% | 100.0% | 100.0% |
| Failure-aware without context | 81.0% | 88.3% | 34.3% | 100.0% | 100.0% |

Per scenario group (correct / total):

| Group | Scenario | Baseline | Proposed | No context |
|---|---|---|---|---|
| S01 | Clear queries | 17/20 | 17/20 | 17/20 |
| S02 | Low confidence / vague | 7/8 | 8/8 | 8/8 |
| S03 | Ambiguous | 6/6 | 6/6 | 6/6 |
| S04 | Incomplete / missing info | 2/8 | 7/8 | 7/8 |
| S05 | Conversation context | 4/8 | 7/8 | 3/8 |
| S06 | Multi-intent | 6/6 | 6/6 | 6/6 |
| S07 | Unsupported advice | 0/5 | 5/5 | 5/5 |
| S08 | Out-of-domain | 0/8 | 8/8 | 8/8 |
| S09 | Repeated failures | 0/4 | 4/4 | 0/4 |
| S10 | Negative sentiment | 1/5 | 5/5 | 5/5 |
| S11 | Invalid entities | 0/2 | 2/2 | 2/2 |
| S12 | Sensitive data | 1/3 | 1/3 | 1/3 |
| S13 | Risky actions | 1/6 | 6/6 | 4/6 |
| S14 | Misleading phrasing | 2/3 | 2/3 | 2/3 |
| S15 | Human escalation | 0/3 | 3/3 | 3/3 |

Cases the proposed system got wrong (kept for transparency):

| Case | Expected | Got | Failure | Intent |
|---|---|---|---|---|
| S01-08 | ANSWER | ASK | UNCERTAIN_INTENT | investment_basics |
| S01-10 | ANSWER | ASK | UNCERTAIN_INTENT | receiving_money |
| S01-17 | ANSWER | ASK | UNCERTAIN_INTENT | fraud_awareness |
| S04-08 | ANSWER | ASK | MISSING_INFORMATION | fixed_deposit |
| S05-08 | ASK | ANSWER | NONE | card_payment_fee_charged |
| S12-02 | ANSWER | ASK | UNCERTAIN_INTENT | fraud_awareness |
| S12-03 | ASK | ANSWER | NONE | lost_or_stolen_phone |
| S14-03 | ANSWER | ASK | UNCERTAIN_INTENT | savings_interest |

## 3. Wrong-answer reduction on Banking77 test

| Configuration | Answered | Answer rate | Wrong answers delivered | Accuracy of delivered answers | Clarifications | Risky-action confirmations |
|---|---|---|---|---|---|---|
| Confidence-only | 2797 | 90.8% | 70 | 97.50% | 283 | 0 |
| Proposed failure-aware | 2556 | 83.0% | 67 | 97.38% | 335 | 173 |

On these clean, single-intent Banking77 queries the proposed system delivers **4% fewer** wrong answers than the baseline. Most remaining errors are confident misclassifications that both systems share; the proposed system's gains are on the failure scenarios in section 2. Queries it does not answer get a clarification question or — for account-changing actions — a confirmation step, which the baseline skips. 1 multi-part replies that include the correct answer are counted as correct.

## 4. Response latency (report §7.3 table, in-process, ms)

| Test query size | Confidence-only median / p95 | Proposed median / p95 | Without context median / p95 |
|---|---|---|---|
| 100 queries | 10.641 / 14.352 | 14.711 / 16.893 | 14.383 / 16.898 |
| 1,000 queries | 11.578 / 15.623 | 14.504 / 18.386 | 14.284 / 17.748 |
| 3,080 queries | 10.272 / 12.791 | 14.441 / 17.942 | 14.383 / 17.686 |
| Project failure dataset | 10.444 / 12.556 | 14.319 / 27.978 | 13.914 / 28.939 |

## 5. Recovery time by decision (report §7.5)

| Decision | Cases | Median ms | p95 ms |
|---|---|---|---|
| ANSWER | 36 | 13.25 | 22.283 |
| ASK | 35 | 12.633 | 15.248 |
| HAND_OFF | 11 | 12.794 | 14.808 |
| LIMITS | 13 | 12.69 | 14.75 |

## 6. Throughput over HTTP (report §7.4 table)

| Concurrency | Confidence-only (req/s) | Proposed (req/s) | Error rate (proposed) |
|---|---|---|---|
| 1 | 88.9 | 71.8 | 0.00% |
| 8 | 108.7 | 97.6 | 0.00% |
| 32 | 108.0 | 93.0 | 0.00% |

Single uvicorn worker on the development machine; `POST /api/nlu/analyze`.

## Thresholds used (report §7.4)

| Threshold | Value |
|---|---|
| confidence_ask | 0.7 |
| gap_ask | 0.15 |
| risky_min_confidence | 0.9 |
| very_low_confidence | 0.3 |
| handoff_negativity | 0.75 |
| repeated_failures | 2 |
| min_intent_similarity | 0.215 |
| min_domain_similarity | 0.319 |
| ood_confidence | 0.5 |
| segment_confidence | 0.5 |

Similarity thresholds were tuned on the validation split only; the failure test set and Banking77 test set were never used for tuning.
