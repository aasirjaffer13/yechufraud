# YechuFraud Model Card

## Model overview

- **Model name:** YechuFraud XGBoost fraud classifier
- **Version:** 1.0.0
- **Model type:** Gradient-boosted decision trees (`XGBClassifier`)
- **Task:** Binary classification of anonymized card transactions as fraudulent or legitimate
- **Output:** Uncalibrated fraud score in `[0, 1]`, a validation-selected alert decision, a configurable risk band, and local SHAP contributions
- **Owner:** Portfolio/research project
- **License:** Educational and portfolio use; review dataset terms separately
- **Artifact directory:** `models/v1.0.0/`

## Intended use

YechuFraud is a decision-support demonstration for:

- Model-development and evaluation practice on severely imbalanced tabular data.
- Comparing precision/recall trade-offs under different thresholds.
- Demonstrating leakage-safe preprocessing and resampling.
- Showing global and transaction-level SHAP explanations.
- Demonstrating offline artifact training and read-only API inference.

## Out-of-scope use

Do not use this model or application for:

- Real banking authorization, account blocking, or customer accusations.
- Automated decisions with financial or legal consequences.
- Regulatory compliance claims.
- Interpreting SHAP values as causal explanations.
- Treating scores as calibrated probabilities without independent validation and calibration evidence.
- Inferring the identity, merchant, location, or protected characteristics of a cardholder.

## Training data

- **Source:** European Credit Card Fraud Detection dataset, ULB Machine Learning Group via Kaggle.
- **Raw records:** 284,807.
- **Raw fraud cases:** 492.
- **Features:** `Time`, anonymized PCA features `V1`–`V28`, and `Amount`.
- **Target:** `Class`; 1 = fraud, 0 = legitimate.
- **Preprocessing:** exact duplicate removal before split; no raw-data mutation.
- **Primary split:** stratified 70/15/15 with seed 42.
- **Training rows:** 198,608, including 331 fraud cases.
- **Validation rows:** 42,559, including 71 fraud cases.
- **Test rows:** 42,559, including 71 fraud cases.
- **Sensitive attributes:** none in the released feature set; this does not eliminate proxy or fairness risks.
- **Dataset fingerprint:** SHA-256 stored in `models/v1.0.0/model_metadata.json` and `reports/preprocessing_summary.json`.

## Modeling pipeline

1. Strict schema, numeric, missing-value, infinite-value, and binary-target validation.
2. Exact duplicate removal before splitting.
3. Stratified primary split and separate chronological split.
4. Feature selection in canonical order. The selected tree model requires no numeric scaling.
5. Class weighting via `scale_pos_weight` derived from training labels only.
6. Validation-only threshold selection maximizing F1.
7. Randomized hyperparameter search with five-fold stratified cross-validation on the training partition, scoring average precision.
8. One-time evaluation of the sealed test partition after selection.
9. Versioned persistence of model, preprocessor, metadata, thresholds, metrics, training configuration, and global SHAP importance.

Final hyperparameters and search results are recorded in `models/v1.0.0/training_config.json` and `reports/optimization_results.json`.

## Evaluation protocol

- Classification threshold selected on validation only.
- Test data excluded from feature engineering, model selection, threshold tuning, and calibration decisions.
- Reported test metrics are a single post-selection estimate.
- Calibration measured with Brier score, log loss, reliability bins, and expected calibration error; no post-hoc calibrator applied.
- Chronological stress test performed separately by refitting on the earliest 70% and evaluating the final 15%.

### Final metrics

The selected model is the untuned XGBoost class-weighted baseline. Randomized search reached a higher mean cross-validated PR-AUC (0.8447) but its held-out validation PR-AUC was lower (0.8031 versus 0.8444), so the baseline was retained. Final configuration: 300 trees, max depth 4, learning rate 0.05, subsample 0.8, colsample by tree 0.8, `scale_pos_weight` 599.02, validation-selected threshold 0.9106 (medium risk starts at 0.4553).

| Metric | Validation | One-time test |
|---|---:|---:|
| PR-AUC / average precision | 0.8444 | 0.7849 |
| ROC-AUC | 0.9736 | 0.9669 |
| Precision | 0.9474 | 0.8462 |
| Recall | 0.7606 | 0.7746 |
| F1 | 0.8438 | 0.8088 |
| False positive rate | 0.0071% | 0.0235% |
| False negative rate | 23.94% | 22.54% |
| Accuracy | 99.953% | 99.939% |
| Confusion matrix (TN / FP / FN / TP) | 42,485 / 3 / 17 / 54 | 42,478 / 10 / 16 / 55 |
| Brier score | 0.000819 | 0.000909 |
| Log loss | 0.00528 | 0.00607 |
| Expected calibration error | 0.00308 | 0.00286 |

The one-time test partition contains 71 fraud cases: PR-AUC falls from 0.8444 on validation to 0.7849 on test, a meaningful drop within the uncertainty expected from such a small rare-class sample. Calibration metrics are measured but no calibration correction was applied; low Brier score and ECE are influenced by the very low base rate.

**Chronological stress test:** refitting the selected configuration on the earliest 70% and evaluating the final 15% produced PR-AUC 0.7593, ROC-AUC 0.9796, precision 0.8837, recall 0.7308, and F1 0.8000 at a validation-selected threshold of 0.9554. The chronological test contains 52 fraud cases (38 TP, 14 FN, 5 FP, 42,504 TN). This separate experiment is not directly comparable to the stratified test.

Final validation/test metrics are stored in:

- `models/v1.0.0/metrics.json`
- `reports/final_evaluation.json`
- `reports/chronological_evaluation.json`

The deployed Model Performance page consumes these artifact metrics through `/model/performance`; it does not use hardcoded display values.

## Explainability

- Global importance: mean absolute SHAP value over a validation sample containing all 71 fraud cases and 3,000 sampled legitimate transactions. Highest mean absolute contributions: V14 (1.884), V4 (1.605), V12 (0.844), V3 (0.675), and V10 (0.647) log-odds.
- SHAP summary plots: `reports/figures/shap_summary_beeswarm.png` and `reports/figures/shap_summary_bar.png` (generated from all 71 validation fraud cases plus 1,000 sampled legitimate validation rows).
- Local explanations: SHAP contributions in log-odds units for the fraud class, computed at prediction time and stored with the prediction. For the dataset’s first (legitimate) row, the model score is 0.00129; the largest decreasing-risk contributions are V3 (-2.044), V14 (-1.542), and V11 (-1.028).
- Raw feature vectors are not stored in prediction history; only derived contribution summaries are retained.
- SHAP values describe model behavior for specific inputs. Correlated or anonymized features can split credit between related variables, and SHAP does not establish causation.

## Performance considerations

- The test partition contains only 71 fraud cases; each fraud case changes recall by approximately 1.4 percentage points.
- Metrics from a random split may be optimistic relative to deployment because temporally adjacent behavior can appear in both training and test partitions.
- The chronological experiment covers only about two days and tests short-horizon temporal sensitivity, not long-term drift.
- False positives and false negatives have asymmetric and context-dependent costs. The F1-optimal threshold is not necessarily operationally optimal.
- The dataset’s PCA features are anonymized, limiting domain-level error analysis.

## Ethical and operational risks

- **Automation bias:** analysts may over-trust model explanations or rankings.
- **Disparate impact:** no protected attributes are available, so fairness cannot be measured directly. Proxy effects may exist.
- **Privacy:** the API accepts transaction features, so deployments require authentication, transport security, retention limits, and access controls. The prototype does not provide these production controls.
- **Feedback loops:** labels may reflect prior enforcement behavior rather than ground truth in real systems.
- **Adversarial behavior:** fraud patterns change, and no adversarial robustness testing has been performed.
- **Concept drift:** no production monitoring or retraining policy is included.

## Limitations

- Historical, anonymized dataset from a limited time window.
- Small rare-class holdout; wide uncertainty around test metrics.
- Uncalibrated model scores.
- No production authentication, authorization, rate limiting, or production audit logging beyond structured request logs and request IDs.
- Alembic migration history covers the initial prediction-history schema; operational backup, restore, and migration rollback drills have not been performed.
- Dockerfiles, Nginx, and Compose are provided and CI-configured for image builds, but Docker runtime execution was unavailable in the local audit environment.
- Frontend and backend are validated locally but not subjected to load or penetration testing.

## Reproducibility and maintenance

- Random seed 42.
- Pinned Python dependencies in `requirements.txt`.
- Frontend lockfile committed.
- Raw dataset excluded from Git; the small versioned inference artifacts under `models/v1.0.0/` are tracked.
- Artifact SHA-256 hashes are verified before joblib deserialization and again during final audit.
- Database startup applies Alembic migration `0001_prediction_history`.
- Re-run the notebooks in `notebooks/` and the scripts in `scripts/` to reproduce metrics and the chronological experiment.
- A material model change requires a new version directory and updated model card; do not overwrite deployed artifacts in place.

## Contact and reporting

This project is not operated as a production service. For portfolio review or issues, open a repository issue with reproduction steps and environment details. Do not submit real customer financial data.