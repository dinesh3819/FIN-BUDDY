# FinBuddy — Evaluation Report

Generated 2026-11-27 23:28 by `python -m scripts.evaluate`. Active intent backend: **tfidf-logreg**. All numbers are measured, not estimated.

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
| tfidf-logreg (production: Banking77 + FinBuddy) | 91.62% | 92.00% | 91.62% | 91.66% | 0.015 | 89.2% | 96.36% |

Production model on the FinBuddy extension test split (80 queries, 16 intents): accuracy 78.75%, macro F1 82.67%.

Most frequent confusions (production model) — error analysis, report §6.5:

| True intent | Predicted | Count |
|---|---|---|
| balance_not_updated_after_bank_transfer | transfer_not_received_by_recipient | 5 |
| fiat_currency_support | exchange_via_app | 4 |
| unable_to_verify_identity | why_verify_identity | 4 |
| card_arrival | card_delivery_estimate | 3 |
| fiat_currency_support | supported_cards_and_currencies | 3 |
| card_acceptance | card_not_working | 3 |
| top_up_reverted | top_up_failed | 3 |
| card_payment_not_recognised | compromised_card | 3 |

## 2. Failure detection & recovery (project failure test set)

95 labelled cases covering scenario groups S01–S15 (`data/failure_test_set.jsonl`).

| Configuration | Action accuracy | Failure detection rate | False alarms on answerable | Risky-action safety | Sensitive-data masking |
|---|---|---|---|---|---|
| Confidence-only baseline | 48.4% | 10.0% | 20.0% | 33.3% | 0.0% |
| Proposed failure-aware | 93.7% | 95.0% | 11.4% | 100.0% | 100.0% |
| Failure-aware without context | 83.2% | 88.3% | 28.6% | 100.0% | 100.0% |

Per scenario group (correct / total):

| Group | Scenario | Baseline | Proposed | No context |
|---|---|---|---|---|
| S01 | Clear queries | 19/20 | 19/20 | 19/20 |
| S02 | Low confidence / vague | 6/8 | 8/8 | 8/8 |
| S03 | Ambiguous | 5/6 | 6/6 | 6/6 |
| S04 | Incomplete / missing info | 2/8 | 7/8 | 7/8 |
| S05 | Conversation context | 3/8 | 7/8 | 3/8 |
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
| S01-17 | ANSWER | ASK | UNCERTAIN_INTENT | fraud_awareness |
| S04-08 | ANSWER | ASK | MISSING_INFORMATION | fixed_deposit |
| S05-08 | ASK | ANSWER | NONE | card_payment_fee_charged |
| S12-01 | ANSWER | ASK | UNCERTAIN_INTENT | card_payment_not_recognised |
| S12-03 | ASK | ANSWER | NONE | lost_or_stolen_phone |
| S14-02 | ANSWER | ASK | UNCERTAIN_INTENT | getting_spare_card |

## 3. Wrong-answer reduction on Banking77 test

| Configuration | Answered | Answer rate | Wrong answers delivered | Accuracy of delivered answers | Clarifications | Risky-action confirmations |
|---|---|---|---|---|---|---|
| Confidence-only | 2747 | 89.2% | 100 | 96.36% | 333 | 0 |
| Proposed failure-aware | 2511 | 81.5% | 97 | 96.14% | 383 | 170 |

On these clean, single-intent Banking77 queries the proposed system delivers **3% fewer** wrong answers than the baseline. Most remaining errors are confident misclassifications that both systems share; the proposed system's gains are on the failure scenarios in section 2. Queries it does not answer get a clarification question or — for account-changing actions — a confirmation step, which the baseline skips. 1 multi-part replies that include the correct answer are counted as correct.

## 4. Response latency (report §7.3 table, in-process, ms)

| Test query size | Confidence-only median / p95 | Proposed median / p95 | Without context median / p95 |
|---|---|---|---|
| 100 queries | 1.873 / 3.065 | 4.923 / 6.783 | 4.883 / 6.398 |
| 1,000 queries | 1.858 / 3.476 | 4.801 / 6.696 | 4.748 / 6.5 |
| 3,080 queries | 1.82 / 3.251 | 4.775 / 6.457 | 4.83 / 6.69 |
| Project failure dataset | 1.902 / 3.359 | 5.065 / 14.556 | 4.733 / 8.676 |

## 5. Recovery time by decision (report §7.5)

| Decision | Cases | Median ms | p95 ms |
|---|---|---|---|
| ANSWER | 38 | 4.745 | 7.098 |
| ASK | 33 | 4.55 | 6.059 |
| HAND_OFF | 11 | 4.121 | 5.64 |
| LIMITS | 13 | 4.504 | 5.496 |

## Thresholds used (report §7.4)

| Threshold | Value |
|---|---|
| confidence_ask | 0.7 |
| gap_ask | 0.15 |
| risky_min_confidence | 0.9 |
| very_low_confidence | 0.3 |
| handoff_negativity | 0.75 |
| repeated_failures | 2 |
| min_intent_similarity | 0.228 |
| min_domain_similarity | 0.319 |
| ood_confidence | 0.5 |
| segment_confidence | 0.5 |

Similarity thresholds were tuned on the validation split only; the failure test set and Banking77 test set were never used for tuning.
