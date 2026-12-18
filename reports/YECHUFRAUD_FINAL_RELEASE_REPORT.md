# YechuFraud Final Release Report

**Project:** YechuFraud  
**Description:** Explainable Machine Learning for Intelligent Financial Fraud Detection.  
**Release date:** 2026-12-19  
**Model version:** 1.0.0  
**Local directory:** local Windows development checkout (personal path intentionally not published)  
**Target repository:** https://github.com/aasirjaffer13/yechufraud

## 1. Release status

YechuFraud is a working, tested, locally running, GitHub-ready explainable fraud-detection prototype. The existing trained model, evaluation history, notebooks, supporting artifacts, and application functionality were preserved. No model retraining, hyperparameter changes, threshold changes, or result alterations were performed.

The application is not a production banking authorization system. Scores are uncalibrated model outputs and SHAP explanations are not causal evidence.

## 2. Rebranding summary

The project was rebranded consistently from its previous working identity to **YechuFraud**.

Updated:

- README title, tagline, descriptions, links, commands, examples, and screenshot captions.
- Model card, security policy, contributing guide, API guide, and deployment guide.
- Python and API module docstrings, application title, OpenAPI description, logger namespace, and root endpoint.
- Frontend browser title, meta description, sidebar brand, footer, page header label, and API error text.
- Frontend package name and lockfile metadata.
- Docker Compose project name, database/user/database defaults, and CI image tags.
- Environment examples and local SQLite/Alembic default database name.
- Notebooks, executed notebook branding, and sanitized notebook outputs.
- Model metadata display name.
- Alembic, migration, report, test, and artifact documentation text.
- Historical completion reports and checklist renamed and rebranded.
- Screenshots recaptured from the final running YechuFraud application.

Compatibility-critical internals were intentionally preserved:

- Python module/package directories under `api/` and `src/`.
- API route paths.
- Database table name `transaction_predictions`.
- Model artifact directory `models/v1.0.0/`.
- Artifact version `1.0.0`.
- Serialized model and preprocessor binaries.
- Historical metric and experiment result values.
- Random seed and validated threshold.

The local SQLite database was renamed from the previous filename to `yechufraud.db`; its schema and prediction history were preserved.

All local machine paths in executed notebook outputs were sanitized. No personal paths, credentials, API keys, `.env` files, raw dataset, virtual environment, or `node_modules` are included in release files.

## 3. Repository structure

```text
yechufraud/
├── .github/workflows/ci.yml
├── api/
│   ├── database/
│   ├── routes/
│   ├── schemas/
│   ├── services/
│   ├── config.py
│   ├── logging_config.py
│   └── main.py
├── docs/
│   ├── API.md
│   ├── DEPLOYMENT.md
│   └── screenshots/
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── package-lock.json
├── migrations/
│   └── versions/0001_prediction_history.py
├── models/
│   ├── README.md
│   └── v1.0.0/
├── notebooks/
├── reports/
├── scripts/
├── src/
├── tests/
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── README.md
├── MODEL_CARD.md
├── SECURITY.md
└── CONTRIBUTING.md
```

The local directory name was not changed because the application, virtual environment, and user workflow depend on the existing path. The public project and repository identity is YechuFraud.

## 4. Environment and dependencies

- Python 3.13.7.
- Virtual environment: `.venv`.
- Backend: FastAPI, Pydantic, SQLAlchemy 2, Alembic, PostgreSQL/psycopg with SQLite development fallback.
- ML: NumPy, pandas, scikit-learn, XGBoost, imbalanced-learn, SHAP.
- Frontend: React 19, TypeScript, Vite 7, Tailwind CSS, Recharts, Vitest.
- Node.js 24.18.0 / npm 11.16.0.
- `pip check`: no broken requirements.
- Alembic head: `0001_prediction_history`.

## 5. Preserved model evaluation

The selected model and historical results are unchanged.

| Metric | Validation | One-time test |
|---|---:|---:|
| PR-AUC | 0.8444 | **0.7849** |
| ROC-AUC | 0.9736 | **0.9669** |
| Precision | 0.9474 | **0.8462** |
| Recall | 0.7606 | **0.7746** |
| F1 | 0.8438 | **0.8088** |
| False positives | 3 | **10** |
| False negatives | 17 | **16** |

Additional recorded facts:

- Validation-selected threshold: `0.910613`.
- Test fraud support: 71 cases.
- Test confusion matrix: TN 42,478 / FP 10 / FN 16 / TP 55.
- Brier score: 0.000909.
- Log loss: 0.00607.
- Expected calibration error: 0.00286.
- Probability calibration was measured but not applied.
- Chronological stress-test PR-AUC: 0.7593; F1: 0.8000; 52 fraud cases in the temporal holdout.
- Model/preprocessor SHA-256 hashes verified after rebranding because binaries were not modified.
- No test data was used for model or threshold selection.

## 6. Automated verification

### Backend and ML

- Backend tests: **67 passed**.
- Python compilation: passed.
- Alembic migration schema/idempotency: passed.
- Artifact SHA-256 integrity checks: passed.
- Notebook validation: four executed notebooks, zero execution errors.
- Notebook personal-path sanitization: no local path markers remain.
- Compose YAML validation: passed.
- Documentation local-link validation: passed, including the final release report after publication updates.

### Frontend

- Vitest files: **3 passed**.
- Tests: **13 passed**.
- TypeScript check/build: passed.
- Production bundle built successfully with Vite 7.

One non-failing `StarletteDeprecationWarning` remains from FastAPI TestClient/httpx compatibility.

## 7. Live application verification

Services remained running after verification:

- Dashboard: http://localhost:5173
- Backend: http://localhost:8000
- Swagger documentation: http://localhost:8000/docs

Verified against the actual running application:

- Health: healthy; model loaded; database connected and initialized.
- Model info: YechuFraud XGBoost classifier, version 1.0.0, 30 features, threshold 0.910613.
- Performance endpoint returned measured values matching the preserved results.
- Single prediction: HTTP 201, persisted, 30 SHAP contributions.
- Batch prediction: HTTP 201; two transactions persisted.
- Invalid negative-amount input: HTTP 422 with sanitized validation detail.
- Exact-ID history search: one matching record; no explanation payload in list response.
- Analytics: reflected stored records and risk distribution.
- SHAP explanation endpoint: 30 contributions; base + contributions reconstructed model log-odds within approximately `9.2e-5`.
- Security headers present; request ID generated.
- All five frontend pages rendered without backend-error state.
- Interactive transaction form rejected invalid input, then successfully submitted a real dataset row and rendered the prediction plus SHAP chart.

Fresh final screenshots:

- `docs/screenshots/overview.png`
- `docs/screenshots/analyze.png`
- `docs/screenshots/history.png`
- `docs/screenshots/performance.png`
- `docs/screenshots/explainability.png`

The local review database contains 23 genuine dataset-derived prediction records accumulated from seeding and live verification. No mock measurements or fabricated transactions are displayed.

## 8. Deployment readiness

Implemented:

- Multi-stage frontend Docker build and Nginx SPA serving.
- Non-root Python backend image.
- Alembic migrations copied into the backend image and applied at startup.
- PostgreSQL persistence through a named Compose volume.
- Explicit required `POSTGRES_PASSWORD`, `CORS_ORIGINS`, and `PUBLIC_API_URL` deployment configuration.
- Container health checks include model loading and database initialization.
- Nginx security headers and SPA fallback.
- CI for Python compilation, backend tests, frontend tests/build, Compose configuration, and both container builds.
- Production build verified locally.

Not verified locally:

- Docker is not installed in this environment, so the Compose stack was not launched locally.
- No cloud hosting deployment was performed.
- No live PostgreSQL server was available locally; migrations were validated on SQLite and use PostgreSQL-compatible SQLAlchemy/Alembic constructs.
- No load, penetration, backup/restore, or failover testing.

## 9. Security summary

- Raw transaction feature vectors are not stored.
- Validation errors do not echo submitted values.
- Unexpected errors return generic messages without stack traces.
- Artifact integrity hashes are verified before deserialization.
- Database queries use bound parameters.
- API security headers and bounded request IDs are present.
- Environment files, databases, caches, raw data, `.venv`, and `node_modules` are excluded from Git.
- No API keys, passwords, or personal machine paths were found in trackable text files.
- The public repository does not include the Kaggle dataset.

Known gaps:

- No authentication or authorization.
- No application-level rate limiting.
- No TLS termination included in the repository.
- Uncalibrated scores and no production drift monitoring.
- SHAP is explanatory, not causal.

## 10. Local commands

Backend:

```powershell
.\.venv\Scripts\Activate.ps1
python -m alembic upgrade head
uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1
```

## 11. GitHub publication

Target repository: https://github.com/aasirjaffer13/yechufraud

- Repository visibility: **public**
- Default branch: **main**
- Repository description: “Explainable machine learning system for imbalanced financial fraud detection using XGBoost, SHAP, FastAPI and React.”
- Creation: succeeded through the existing authenticated Git Credential Manager session with `repo` scope; no token was printed, pasted into source, or committed.
- The pre-existing `frauddetection` repository was inspected and left untouched.
- No force push was used.

## 12. Remaining limitations

- The application is a decision-support prototype, not production banking software.
- Only 71 fraud cases exist in the primary test partition.
- Random-split test metrics can be optimistic relative to future temporal behavior.
- Docker/cloud runtime and live PostgreSQL deployment remain unverified locally.
- Authentication, edge rate limiting, TLS, production observability, and backup drills remain future work.
- No probability calibration has been applied.

## 13. Git release verification

- Git initialized locally on branch `main`.
- Initial release commit: `fe49b8449c91f795eef1131e897328818fa1f790`
- Commit message: `Initial release: YechuFraud Fraud Detection System`
- Remote: `https://github.com/aasirjaffer13/yechufraud.git`
- `git ls-remote origin refs/heads/main` resolved to the same initial commit hash after push.
- GitHub API reported the repository as public with the expected description and `main` default branch.
- The remote README contained the current YechuFraud branding and no legacy project branding.
- Remote screenshot assets returned HTTP 200 as `image/png`.
- This report was subsequently updated with the verified publication details and committed to the same `main` branch; the live remote HEAD can be inspected at the repository URL.
- No Git history existed before the local initialization, so there are no earlier commits that could contain secrets or prohibited data.