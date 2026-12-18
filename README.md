# YechuFraud

> **Explainable Machine Learning for Intelligent Financial Fraud Detection.**
>
> [GitHub repository](https://github.com/aasirjaffer13/yechufraud)

YechuFraud is an end-to-end, explainable financial fraud-detection platform: leakage-safe model development, SHAP explanations, a FastAPI prediction service, PostgreSQL prediction history, and a React analytics dashboard.

> **Decision-support prototype only.** YechuFraud is not a production banking authorization system. Scores are model outputs and are not presented as calibrated real-world fraud probabilities unless calibration evidence supports that interpretation.

## Project overview

The platform demonstrates a realistic fraud workflow:

1. Validate and explore the European credit-card dataset.
2. Split data without leakage and keep a test partition sealed.
3. Compare supervised baselines, unsupervised anomaly detection, class weighting, undersampling, and SMOTE.
4. Optimize hyperparameters using training-fold cross-validation.
5. Select an operating threshold on validation data.
6. Evaluate the sealed test partition once, evaluate a separate chronological stress test, and record genuine results.
7. Serialize a versioned pipeline, threshold, metadata, metrics, and global SHAP importance.
8. Serve single/batch predictions, store prediction history without raw financial features, and explain stored outcomes.
9. Display real backend data in a dark fintech analytics interface.

## Problem statement

Fraud is extremely rare relative to legitimate card activity. A model can achieve misleadingly high accuracy by predicting “legitimate” almost always, while detecting almost no fraud. YechuFraud therefore evaluates precision, recall, F1, ROC-AUC, average precision (PR-AUC), false positive/negative rates, and threshold trade-offs rather than optimizing accuracy.

## Why fraud detection is challenging

- **Severe class imbalance:** fraud is approximately 0.17% of this dataset.
- **Asymmetric costs:** false positives create customer friction and review workload; false negatives can cause direct financial loss.
- **Threshold dependence:** a useful model needs an operating point selected against validation evidence, not a default 0.5 cutoff.
- **Distribution shift:** historical transaction patterns do not guarantee future behavior.
- **Weak temporal evidence:** this dataset spans roughly two days, so it cannot establish long-term stability.
- **Interpretability needs:** analysts need usable reasons for alerts, while SHAP can only describe model behavior—not causation.
- **Probability calibration:** a ranking model can be useful without producing literal fraud probabilities. Calibration must be measured separately.

## Dataset

Source: [European Credit Card Fraud Detection — Kaggle](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud)

Place the original file at:

```text
data/raw/creditcard.csv
```

Verified locally:

| Property | Value |
|---|---:|
| Raw rows | 284,807 |
| Columns | 31 |
| Fraud rows | 492 |
| Legitimate rows | 284,315 |
| Missing values | 0 |
| Exact duplicate rows | 1,081 |
| Elapsed-time span | 172,792 seconds (~2 days) |
| SHA-256 | `76274b691b16a6c49d3f159c883398e03ccd6d1ee12d9d8ee38f4b4b98551a89` |

The dataset is **not** committed. See `reports/eda_summary.json` for the generated EDA summary.

## Architecture

```mermaid
flowchart TB
    CSV[creditcard.csv] --> EDA[01 EDA notebook]
    EDA --> PRE[02 Preprocessing notebook]
    PRE --> BASE[03 Baseline experiments]
    BASE --> OPT[04 Optimization and one-time test evaluation]
    OPT --> ART[Versioned artifacts<br/>model · thresholds · metrics · SHAP]
    ART --> API[FastAPI service]
    API --> MIG[Alembic migrations]
    MIG --> DB[(PostgreSQL<br/>prediction history)]
    ART --> UI[React dashboard]
    API --> SHAP[Stored local SHAP explanations]
    DB --> UI
    SHAP --> UI
```

Training is strictly offline. API requests load immutable, hash-verified artifacts and never train or modify a model.

## Technology stack

| Layer | Technology |
|---|---|
| Data/ML | Python 3.13, NumPy, pandas, scikit-learn, XGBoost, imbalanced-learn |
| Explainability | SHAP TreeExplainer |
| Visual evaluation | Matplotlib, Seaborn, Plotly, Recharts |
| Backend | FastAPI, Pydantic, SQLAlchemy 2, Alembic |
| Database | PostgreSQL; SQLite for local development/tests |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Recharts |
| Testing | pytest, FastAPI TestClient, Vitest, TypeScript compiler |
| Delivery | Docker, Docker Compose, GitHub Actions |

## Repository layout

```text
.
├── api/
│   ├── database/           # ORM model, engine, migrations, sessions
│   ├── routes/             # health, model, prediction, analytics, explanation routes
│   ├── schemas/            # Pydantic request/response contracts
│   ├── services/           # artifact inference and prediction repository
│   ├── config.py           # environment settings
│   ├── logging_config.py   # structured JSON logging
│   └── main.py             # application factory and lifespan
├── alembic.ini             # database migration configuration
├── migrations/             # versioned Alembic migrations
├── data/raw/               # original dataset (Git-ignored)
├── docs/                   # API/deployment guides and genuine screenshots
├── frontend/src/           # React dashboard
├── models/v1.0.0/          # small versioned inference artifacts (tracked)
├── notebooks/              # executed EDA, preprocessing, baseline, optimization
├── reports/                # genuine metrics, tracked figures, experiment log, summaries
├── scripts/                # reproducibility and evaluation utilities
├── src/
│   ├── preprocessing/      # schema validation, splits, feature pipelines
│   ├── models/             # experiments, search, artifact persistence
│   ├── evaluation/         # metrics, calibration, threshold curves, plots
│   ├── explainability/     # SHAP explanation service
│   └── utils/
├── tests/                  # ML, migration, database, security, and API tests
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── SECURITY.md
└── README.md
```

## Installation

### Prerequisites

- Python 3.13
- Node.js 20.19+ or 22.12+
- Git
- Optional: Docker Desktop for container deployment

### Backend and ML environment

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If script execution is restricted in PowerShell, use `.\.venv\Scripts\python.exe` directly instead of activating.

### Frontend

```powershell
Set-Location frontend
npm ci
Copy-Item .env.example .env
Set-Location ..
```

The default frontend API URL is `http://localhost:8000`.

## Dataset setup

Download the dataset manually from Kaggle, extract `creditcard.csv`, and place it at `data/raw/creditcard.csv`. The Kaggle CLI is not required.

The committed raw file is intentionally excluded by `.gitignore`. To confirm the download is the expected file, compare the SHA-256 shown above.

## Model training

Run notebooks in order from the repository root:

```powershell
python -m nbconvert --to notebook --execute notebooks/01_eda.ipynb --inplace --ExecutePreprocessor.timeout=1800
python -m nbconvert --to notebook --execute notebooks/02_preprocessing.ipynb --inplace --ExecutePreprocessor.timeout=1800
python -m nbconvert --to notebook --execute notebooks/03_baseline_models.ipynb --inplace --ExecutePreprocessor.timeout=3600
python -m nbconvert --to notebook --execute notebooks/04_model_optimization.ipynb --inplace --ExecutePreprocessor.timeout=7200
```

Notebook 04 reuses a completed search configuration when `reports/optimization_results.json` and `reports/randomized_search_cv.csv` already exist, which avoids repeating the roughly ten-minute CPU search. To force a fresh full search, delete those two files or set `USE_CACHED_SEARCH = False` in the notebook before execution.

Notebook roles:

| Notebook | Purpose |
|---|---|
| `01_eda.ipynb` | Data quality, class imbalance, distributions, correlations, outliers, duplicates |
| `02_preprocessing.ipynb` | Deduplication policy, stratified and chronological splits, training-only scaling |
| `03_baseline_models.ipynb` | Logistic Regression, Random Forest, XGBoost, Isolation Forest, weighting/resampling experiments |
| `04_model_optimization.ipynb` | Randomized search, thresholding, calibration checks, final artifacts, one-time test evaluation |

Then generate the chronological holdout stress test and sample explanation:

```powershell
.\.venv\Scripts\python.exe scripts\evaluate_chronological.py
.\.venv\Scripts\python.exe scripts\generate_shap_report.py
.\.venv\Scripts\python.exe scripts\generate_explanation.py
```

### Preprocessing and leakage controls

- Exact duplicates were removed before splitting; raw data remains untouched.
- Primary evaluation uses a reproducible stratified 70/15/15 split.
- A separate chronological 70/15/15 experiment tests temporal sensitivity.
- Scaling is fit on training data only.
- SMOTE and undersampling operate on training data only.
- Hyperparameter search uses five-fold `StratifiedKFold` on the training partition.
- The test partition is untouched until model and threshold selection are complete.

After removing 1,081 exact duplicates, the primary split contains:

| Partition | Rows | Fraud cases |
|---|---:|---:|
| Train | 198,608 | 331 |
| Validation | 42,559 | 71 |
| Test | 42,559 | 71 |

The chronological split has different fraud prevalence across periods; its metrics are reported separately and are not directly comparable with the random-split test result.

## Model selection and evaluation methodology

Primary metric: **PR-AUC / average precision**, because it focuses on ranking quality for the rare fraud class. Secondary considerations: precision, recall, F1, false positive/negative counts, and the practical threshold trade-off. ROC-AUC is reported but is less informative under extreme imbalance.

The validation-selected threshold maximizes F1 on the validation partition. This is an explicit operating choice. A different threshold should be chosen if review capacity or loss costs change.

Probability calibration is measured with Brier score, log loss, a reliability table, and expected calibration error. **No post-hoc calibration was applied.** The API labels scores as uncalibrated.

SHAP TreeExplainer values are reported in log-odds units. They explain model behavior for a given input and are not causal evidence.

### Final results

The strongest untuned validation model was XGBoost with training-only `scale_pos_weight = 599.02`. Ten-sample, five-fold randomized search improved mean cross-validated PR-AUC to 0.8447, but its held-out validation PR-AUC was 0.8031—below the untuned model’s 0.8444. The untuned baseline was therefore retained rather than assuming optimization helped.

Final model: **XGBoost, 300 trees, max depth 4, learning rate 0.05, subsample 0.8, colsample 0.8, scale_pos_weight 599.02, threshold 0.9106.**

| Metric | Validation | One-time test |
|---|---:|---:|
| PR-AUC (average precision) | 0.8444 | 0.7849 |
| ROC-AUC | 0.9736 | 0.9669 |
| Precision | 0.9474 | 0.8462 |
| Recall | 0.7606 | 0.7746 |
| F1 | 0.8438 | 0.8088 |
| False positive rate | 0.0071% | 0.0235% |
| False negative rate | 23.94% | 22.54% |
| Confusion matrix (TN / FP / FN / TP) | 42,485 / 3 / 17 / 54 | 42,478 / 10 / 16 / 55 |

The test partition contains 71 fraud cases; each missed fraud changes recall by about 1.4 percentage points. Test PR-AUC is lower than validation PR-AUC, so the validation estimate should not be presented as the expected deployment result.

Calibration was measured, not corrected: test Brier score 0.000909, log loss 0.00607, and expected calibration error 0.00286. Low values are partly driven by the overwhelming number of legitimate transactions and do not prove calibrated operational probabilities.

**Chronological stress test (separate model refit, not the primary test):** the selected configuration was fitted on the earliest 70%, thresholded on the next 15%, and evaluated on the final 15% (52 fraud cases). At threshold 0.9554: PR-AUC 0.7593, ROC-AUC 0.9796, precision 0.8837, recall 0.7308, F1 0.8000, with 5 false positives and 14 false negatives. This confirms sensitivity to temporal segmentation but cannot establish long-term robustness.

Global mean absolute SHAP importance on the validation sample ranked V14, V4, V12, V3, and V10 highest. These rankings are model behavior, not causal effects.

Generated artifacts:

- `reports/figures/` contains tracked validation/test/chronological diagnostic plots and SHAP summary plots generated by the executed workflow.
- `reports/baseline_validation.csv`
- `reports/imbalance_validation.csv`
- `reports/randomized_search_cv.csv`
- `reports/optimization_results.json`
- `reports/final_evaluation.json`
- `reports/chronological_evaluation.json`
- `reports/figures/shap_summary_beeswarm.png` and `shap_summary_bar.png`
- `models/v1.0.0/metrics.json`

No metric in the UI or documentation is hardcoded demonstration data. The Model Performance page reads the active artifact metrics through `/model/performance`.

## Risk classification

Risk bands are configurable in `.env`:

- `RISK_MEDIUM_THRESHOLD`
- `RISK_HIGH_THRESHOLD`
- `PREDICTION_THRESHOLD`

When overrides are absent, values are loaded from the model metadata. The initial artifact uses a high-risk boundary equal to the validation-selected alert threshold and a medium boundary at half that score. Risk bands are operational heuristics over uncalibrated scores; they are not clinical or financial guarantees.

## API

Start the backend:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

OpenAPI documentation: <http://localhost:8000/docs>  
Detailed request/response guide: [docs/API.md](docs/API.md)

| Method | Path | Description |
|---|---|---|
| GET | `/health` | API/model/database health |
| GET | `/model/info` | Version, supported features, thresholds, global SHAP |
| GET | `/model/performance` | Validation/test metrics and comparison |
| POST | `/predict` | Score one transaction and persist its explanation |
| POST | `/predict/batch` | Score up to 1,000 transactions |
| GET | `/transactions` | Filter/search paginated prediction history |
| GET | `/analytics/summary` | Dashboard aggregates and recent predictions |
| GET | `/explain/global` | Global feature importance |
| GET | `/explain/{transaction_id}` | Stored local SHAP explanation |

Example request (`scripts/example_transaction.json` is the dataset’s first row and is accepted directly):

```powershell
$body = Get-Content scripts\example_transaction.json -Raw
Invoke-RestMethod -Uri http://localhost:8000/predict -Method Post -ContentType 'application/json' -Body $body
```

The request accepts `time`, `v1`…`v28`, `amount`, and an optional timezone-aware `transaction_timestamp`. Dataset-style aliases (`Time`, `V1`…`V28`, `Amount`) are also accepted. Missing, extra, non-finite, and negative time/amount values are rejected with a structured 422 response.

### Database

Alembic owns schema creation and evolution. The application applies `alembic upgrade head` during startup; manual commands are:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

Stored columns include ID, event timestamp, binary prediction, fraud score, risk category, model version, creation time, and SHAP contributions. **Raw feature vectors are not stored.** Migration `0001_prediction_history` is tracked with the code.

PostgreSQL example:

```text
DATABASE_URL=postgresql+psycopg://yechufraud:CHANGE_ME@localhost:5432/yechufraud
```

SQLite is the local fallback and is used in tests. See [database migration guidance](docs/DEPLOYMENT.md#database-migrations).

## Frontend

```powershell
Set-Location frontend
npm run dev
```

Open <http://localhost:5173>.

Pages:

- **Overview:** real totals, potential fraud count, legitimate count, average score, risk distribution, activity, recent predictions.
- **Transaction analysis:** validated 30-feature form, prediction, risk band, and local SHAP contributions.
- **History:** search, risk/prediction filters, pagination, explanation links.
- **Model performance:** genuine validation/test metrics, confusion matrix, calibration diagnostics, model comparison.
- **Explainability:** global SHAP importance and stored local explanations.

The interface uses deep charcoal/navy surfaces with restrained blue and cyan accents, semantic amber/coral risk states, and consistent panel/table components. Loading, empty, error, validation, and success states are handled explicitly. Empty states are used when no genuine backend history exists; no fake transaction rows or performance values are rendered.

## Screenshots

These captures were taken from the locally running API and Vite frontend using headless Chrome after the final YechuFraud blue/cyan redesign. The local review database contained 23 genuine dataset-derived prediction records accumulated through seeded review data and live single, batch, invalid-input, and interactive-form verification. No synthetic rows or mock performance values were used.

To repeat the local review after starting the API and frontend, run `python scripts/seed_demo_predictions.py`.

### Overview

![YechuFraud overview dashboard with real local prediction history](docs/screenshots/overview.png)

### Transaction analysis

![YechuFraud transaction analysis with validated input, prediction result, and local SHAP contributions](docs/screenshots/analyze.png)

### Prediction history

![YechuFraud prediction history with filters and search](docs/screenshots/history.png)

### Model performance

![YechuFraud model performance and confusion matrix](docs/screenshots/performance.png)

### Explainability

![YechuFraud global and local SHAP explanations](docs/screenshots/explainability.png)

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Tests cover preprocessing validation, leakage-aware split boundaries, duplicate handling, training-only scaling, artifact integrity/tamper detection, published metric consistency, prediction reproducibility, API/artifact agreement, SHAP additivity, sanitized validation errors, security headers, SQL-injection-safe history search, Alembic schema/idempotency, database persistence/aggregation, analytics, missing artifacts, graceful database outage, notebook validity, and API contracts.

Frontend verification:

```powershell
Set-Location frontend
npm test
npm run typecheck
npm run build
```

The 470 KB model artifact and its metadata are tracked so the API and artifact tests work immediately after clone. If artifacts are regenerated from scratch, the tests that depend on them are skipped only while the directory is absent.

## Security and privacy

- 30-feature Pydantic validation rejects missing, extra, non-finite, out-of-range, and naive-timestamp inputs.
- Validation errors omit submitted input values, and unexpected errors return generic messages without stack traces.
- Raw transaction features are never persisted or returned in history responses.
- Prediction history stores only outcomes and derived SHAP contributions.
- SHA-256 digests are verified before joblib artifacts are deserialized.
- API response headers include defensive browser headers and a bounded `X-Request-ID`.
- SQLAlchemy uses bound parameters; history search is injection-safe.
- CORS origins, database URL, thresholds, and model path are environment-configured; `.env*` files and local databases are Git-ignored.
- Containers run as non-root/read-only-image-compatible processes with `no-new-privileges`; Compose requires an explicit PostgreSQL password.

Detailed security notes and limitations are in [SECURITY.md](SECURITY.md). **There is no API authentication or rate limiting**; this remains a prototype.

## Deployment

The Compose stack starts PostgreSQL, the FastAPI backend, and the nginx-served frontend. Production configuration requires an explicit environment file; no insecure password default is embedded.

```powershell
Copy-Item .env.production.example .env.production
# Edit .env.production: replace every change-me value and set the public URLs/origins.
docker compose --env-file .env.production up -d --build
```

Services:

- Frontend: <http://localhost:3000>
- API: <http://localhost:8000>
- API docs: <http://localhost:8000/docs>

The backend container applies Alembic migrations at startup and uses the `postgres_data` named volume for persistence. Full single-host, managed PostgreSQL, and static-frontend guidance is in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

**Local verification note:** Docker Desktop is not installed in the development environment, so the container stack could not be built or run locally. Compose YAML and Dockerfiles were reviewed and Compose YAML parsed by tests; CI adds Docker image build checks for a hosted runner. No cloud deployment or production hosting is claimed.

## Reproducibility

- Fixed Python, ML, and frontend dependency versions.
- Random seed `42` recorded in configs.
- Raw dataset fingerprint recorded.
- Split indices, class counts, and strategy recorded.
- Training configuration and best parameters saved with the model.
- Artifact hashes included in metadata.
- Tables and test metrics distinguish validation from one-time test evaluation.
- Notebook outputs are genuine executed results.

## Limitations

- Historical, anonymized dataset from a limited time window; not evidence of production banking performance.
- Only 71 fraud cases in the primary test partition, so performance uncertainty is substantial.
- Random splits can leak temporal structure. The chronological stress test uses only about two days of data and cannot prove long-term robustness.
- Scores are uncalibrated.
- SHAP is not causal analysis.
- Risk bands and threshold policies are prototype heuristics.
- No merchant, customer, device, velocity, chargeback, or case-management features are available in this dataset.
- The API has no authentication, rate limiting, or production audit controls.
- Docker runtime execution was unavailable in the local audit environment; CI includes container build checks but no live cloud deployment exists.
- This is not suitable for real financial decisions.

## Future improvements

- Add probability calibration comparison (isotonic/Platt) with proper cross-validation and report calibration-sensitive threshold effects.
- Add temporal and out-of-time model validation across multiple periods and transaction cohorts.
- Add drift monitoring and artifact lifecycle controls.
- Add authentication, role-based access, audit trails, and review workflow.
- Add batch upload UI and case-management actions.
- Add confidence intervals or bootstrap evaluation for rare-class metrics.
- Add frontend end-to-end browser tests and accessibility automation.
- Add production secrets management, edge rate limiting, image scanning, and hosted observability.

## Documentation

- [API guide](docs/API.md)
- [Deployment guide](docs/DEPLOYMENT.md)
- [Security policy](SECURITY.md)
- [Contributing guide](CONTRIBUTING.md)
- [Model card](MODEL_CARD.md)
- [Experiment log](reports/experiment_log.md)
- [Project completion checklist](reports/YECHUFRAUD_PROJECT_COMPLETION_CHECKLIST.md)
- [Project completion audit](reports/YECHUFRAUD_PROJECT_COMPLETION_REPORT.md)
- [Final release report](reports/YECHUFRAUD_FINAL_RELEASE_REPORT.md)
- [EDA summary](reports/eda_summary.json)
- [Preprocessing summary](reports/preprocessing_summary.json)

## License and attribution

The dataset is provided by the ULB Machine Learning Group through Kaggle under its dataset terms. Review the Kaggle dataset page before redistributing data. YechuFraud code is provided for educational and portfolio purposes.
