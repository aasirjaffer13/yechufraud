# YechuFraud Experiment Log

This log records experiments that were actually executed. Values below are validation-partition results unless stated otherwise. The primary test partition was not used for model selection.

## Protocol

- Dataset: European credit-card fraud dataset, SHA-256 `76274b691b16a6c49d3f159c883398e03ccd6d1ee12d9d8ee38f4b4b98551a89`.
- Raw rows: 284,807. Exact duplicates removed before splitting: 1,081. Modeling rows: 283,726.
- Primary split: stratified 70/15/15 with random seed 42. Train 198,608 rows / 331 fraud; validation 42,559 / 71 fraud; test 42,559 / 71 fraud.
- Secondary split: chronological 70/15/15 with equal-timestamp groups kept together.
- Threshold selection: maximize F1 on validation predictions.
- Primary ranking metric: average precision (PR-AUC).
- Test partition: evaluated once after final model and threshold selection.

## EDA findings

- No missing or infinite feature values.
- Fraud prevalence: 492 / 284,807 = 0.1727%.
- Majority-class baseline accuracy would be 99.8273% with zero fraud recall.
- Fraudulent amount mean is 122.21 versus 88.29 for legitimate rows, but the fraudulent median is lower (9.25 versus 22.00).
- Largest absolute Pearson correlations with the target: V17 (-0.3265), V14 (-0.3025), V12 (-0.2606), V10 (-0.2169).
- 1,081 exact duplicate rows, including 19 fraud rows, motivated deduplication before splitting.
- No rows were removed for IQR outliers because extreme values can carry fraud signal.

Artifacts: `reports/eda_summary.json`, `notebooks/01_eda.ipynb`.

## Phase 1 — Baseline validation experiments

| Experiment | PR-AUC | ROC-AUC | Precision | Recall | F1 | Threshold |
|---|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 0.6877 | 0.9649 | 0.8060 | 0.7606 | 0.7826 | 0.0563 |
| Random Forest (300 trees) | 0.8269 | 0.9529 | 0.9825 | 0.7887 | 0.8750 | 0.4886 |
| XGBoost | 0.8262 | 0.9746 | 0.9643 | 0.7606 | 0.8504 | 0.3996 |
| Isolation Forest | 0.0866 | 0.9277 | 0.2027 | 0.2113 | 0.2069 | 0.9991 |

Isolation Forest used no labels in fitting. Its scores were quantile-mapped from the negative decision function. Its very low PR-AUC demonstrates that unsupervised anomalies are not equivalent to labeled fraud.

Random Forest training was much slower than XGBoost on CPU. No GPU acceleration was assumed.

Artifacts: `reports/baseline_validation.csv`, `reports/baseline_validation.json`, `notebooks/03_baseline_models.ipynb`.

## Phase 2 — Imbalanced-learning experiments

| Experiment | PR-AUC | ROC-AUC | Precision | Recall | F1 | Threshold |
|---|---:|---:|---:|---:|---:|---:|
| XGBoost + scale_pos_weight | **0.8444** | 0.9736 | 0.9474 | 0.7606 | 0.8438 | 0.9106 |
| XGBoost + random undersampling (10%) | 0.7406 | 0.9798 | 0.8966 | 0.7324 | 0.8062 | 0.9799 |
| XGBoost + SMOTE (10%) | 0.8390 | 0.9766 | 1.0000 | 0.7746 | 0.8730 | 0.9343 |
| XGBoost + SMOTE then undersampling | 0.8354 | 0.9749 | 0.9333 | 0.7887 | 0.8550 | 0.9646 |

All resampling was training-only. SMOTE achieved the best validation F1 by one false negative relative to class weighting, but `scale_pos_weight` produced the best PR-AUC and retained all real training examples. The final family selection used validation PR-AUC because F1 depends on a single tuned threshold and is more sensitive to seven additional fraud counts.

Artifacts: `reports/imbalance_validation.csv`, `reports/imbalance_validation.json`.

## Phase 3 — Hyperparameter optimization

Model: XGBoost with training-only `scale_pos_weight`.

Search: `RandomizedSearchCV`, 10 parameter samples, five-fold stratified cross-validation on the training partition only, scoring `average_precision`, random seed 42. The bounded search covered tree count, depth, learning rate, subsampling, regularization, minimum child weight, gamma, and class weight.

Search completed in about 599 seconds. Best mean cross-validated PR-AUC was 0.8447. Best sampled parameters: 300 trees, max depth 6, learning rate 0.025, subsample 1.0, colsample 0.8, min child weight 6, gamma 0.3, L2 regularization 0.5, `scale_pos_weight` 299.51.

However, the tuned model scored validation PR-AUC 0.8031 (ROC-AUC 0.9821, precision 1.0000, recall 0.7465, F1 0.8548, threshold 0.9827), below the untuned class-weighted model’s validation PR-AUC of 0.8444. The untuned baseline was therefore retained. This is an example of cross-validated tuning not improving a single held-out validation split; the test set was not consulted for the decision.

Artifacts: `reports/optimization_results.json`, `reports/randomized_search_cv.csv`, `notebooks/04_model_optimization.ipynb`.

## Phase 4 — Final sealed test evaluation and calibration

Selected model: XGBoost with `scale_pos_weight = 599.02`, 300 trees, max depth 4, learning rate 0.05, subsample 0.8, colsample 0.8, validation-selected threshold 0.9106.

| Metric | Validation | One-time test |
|---|---:|---:|
| PR-AUC | 0.8444 | 0.7849 |
| ROC-AUC | 0.9736 | 0.9669 |
| Precision | 0.9474 | 0.8462 |
| Recall | 0.7606 | 0.7746 |
| F1 | 0.8438 | 0.8088 |
| False positive rate | 0.0071% | 0.0235% |
| False negative rate | 23.94% | 22.54% |
| Confusion matrix (TN / FP / FN / TP) | 42,485 / 3 / 17 / 54 | 42,478 / 10 / 16 / 55 |
| Brier score | 0.000819 | 0.000909 |
| Log loss | 0.00528 | 0.00607 |
| Expected calibration error | 0.00308 | 0.00286 |

The test PR-AUC is lower than validation PR-AUC. With only 71 test fraud cases, uncertainty is substantial and validation performance should not be presented as the expected deployment result.

No post-hoc probability calibration was applied. Brier score, log loss, reliability bins, and expected calibration error are reported as measured; low aggregate calibration error is influenced by the very low fraud base rate and does not by itself prove that scores are reliable real-world probabilities.

Artifacts: `reports/final_evaluation.json`, `models/v1.0.0/metrics.json`, `models/v1.0.0/model_metadata.json`.

## Phase 5 — Chronological stress test

The selected XGBoost configuration was refit on the earliest 70% of rows (198,607 rows, 366 fraud), thresholded on the next 15% (42,558 rows, 55 fraud), and evaluated on the final 15% (42,561 rows, 52 fraud). Training-only `scale_pos_weight` for this experiment was derived from the chronological training segment.

At validation-selected threshold 0.9554, chronological test results were: PR-AUC 0.7593, ROC-AUC 0.9796, precision 0.8837, recall 0.7308, F1 0.8000, 5 false positives, 14 false negatives, 38 true positives, and 42,504 true negatives. Fraud prevalence differed across periods, so this separate stress test is not directly comparable to the primary stratified test.

Artifacts: `reports/chronological_evaluation.json`, `reports/figures/chronological/`.

## Phase 6 — Explainability and serving verification

- Global SHAP importance was computed on all 71 validation fraud rows plus 3,000 sampled legitimate validation rows. Top mean absolute contributions: V14, V4, V12, V3, V10.
- SHAP summary plots were generated from all 71 validation fraud rows plus 1,000 sampled legitimate rows: `reports/figures/shap_summary_beeswarm.png` and `shap_summary_bar.png`.
- The first dataset row (legitimate) scored 0.00129. Its largest decreasing-risk contributions were V3 (-2.044), V14 (-1.542), and V11 (-1.028) in log-odds units.
- Local API predictions were reproduced with identical scores for identical input.
- The dashboard was exercised against a live API using genuine dataset rows submitted through `/predict/batch` and the interactive form. Screenshots under `docs/screenshots/` show real backend responses, not mock data.

## Reproducibility notes

- All models are CPU-compatible.
- Random seed: 42.
- Package versions are recorded in `requirements.txt`, `reports/preprocessing_summary.json`, and artifact metadata.
- Artifact model and preprocessor SHA-256 hashes are stored in `model_metadata.json`.
- Notebook executions are preserved with outputs.
- The raw dataset is Git-ignored and is not synthesized or redistributed.

## Post-implementation completion audit — 2026-12-18

No model retraining or hyperparameter/threshold changes were performed during the completion audit. The existing selected artifact and all historical experiment results were preserved.

- Artifact SHA-256 hashes were re-verified against `model_metadata.json`.
- The published validation/test metrics were re-read from `models/v1.0.0/metrics.json` and locked by tests.
- The model pipeline was reloaded from disk and API predictions matched direct pipeline inference for the same genuine dataset row.
- A live single-prediction request returned the expected score of 0.0012904867762699723 for the dataset’s first row.
- A live two-row batch request succeeded and persisted both predictions.
- Live SHAP reconstruction from stored base value and all 30 contributions differed from the model log-odds by approximately 7.6e-7.
- Prediction history returned stored rows without raw features or explanation payloads in list responses.
- A malformed request returned a sanitized 422 without echoing the submitted private marker.
- API security headers and bounded request IDs were verified.
- SQLite startup applied Alembic revision `0001_prediction_history`; CLI `alembic current/history` report the same head.
- The final dashboard was exercised against the live API; screenshots use 23 genuine dataset-derived prediction records and the final YechuFraud blue/cyan interface.
- Backend and frontend verification results are recorded in `reports/YECHUFRAUD_PROJECT_COMPLETION_REPORT.md`.

Historical validation result remains PR-AUC 0.8444 with threshold 0.910613. Primary test results remain PR-AUC 0.7849, ROC-AUC 0.9669, precision 0.8462, recall 0.7746, F1 0.8088, 10 false positives, and 16 false negatives. The chronological stress-test result remains PR-AUC 0.7593 with its stated limitations.

## Interpretation boundaries

- The test partition contains only 71 fraud cases; each fraud case changes recall by about 1.4 percentage points.
- The dataset spans about two days and cannot support claims of long-term production stability.
- SHAP contributions describe model behavior, not causation.
- Results from this historical, anonymized dataset are not evidence of real banking deployment or financial savings.