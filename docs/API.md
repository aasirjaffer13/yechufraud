# YechuFraud API Guide

Base URL for local development: `http://localhost:8000`  
Interactive OpenAPI documentation: `/docs`  
ReDoc: `/redoc`

The API is a decision-support prototype. It has **no authentication or rate limiting** and must not be exposed as a public production banking API without an access-control layer.

## Request format

All endpoints except `/` return JSON. Send `Content-Type: application/json`. Unknown fields are rejected.

A transaction requires exactly these model inputs:

- `time`: non-negative elapsed seconds
- `v1` … `v28`: anonymized PCA features
- `amount`: non-negative transaction amount
- `transaction_timestamp` (optional): timezone-aware ISO-8601 timestamp; defaults to receipt time

Dataset-style aliases are accepted: `Time`, `V1`…`V28`, and `Amount`.

```json
{
  "time": 0.0,
  "amount": 149.62,
  "v1": -1.3598071336738,
  "v2": -0.0727811733098497,
  "v3": 2.53634673796914,
  "v4": 1.37815522427443,
  "v5": -0.338320769942518,
  "v6": 0.462387777762292,
  "v7": 0.239598554061257,
  "v8": 0.0986979012610507,
  "v9": 0.363786969611213,
  "v10": 0.0907941719789316,
  "v11": -0.551599533260813,
  "v12": -0.617800855762348,
  "v13": -0.991389847235408,
  "v14": -0.311169353699879,
  "v15": 1.46817697209427,
  "v16": -0.470400525259478,
  "v17": 0.207971241929242,
  "v18": 0.0257905801985591,
  "v19": 0.403992960255733,
  "v20": 0.251412098239705,
  "v21": -0.018306777944153,
  "v22": 0.277837575558899,
  "v23": -0.110473910188767,
  "v24": 0.0669280749146731,
  "v25": 0.128539358273528,
  "v26": -0.189114843888824,
  "v27": 0.133558376740387,
  "v28": -0.0210530534538215
}
```

Missing, extra, non-finite, out-of-range, and naive-timestamp values return `422`. Validation details intentionally omit submitted input values.

## Endpoints

### `GET /health`

Returns model and database availability. HTTP `503` is used if the database is unreachable.

```json
{
  "status": "healthy",
  "model_loaded": true,
  "database_connected": true,
  "database_initialized": true,
  "model_version": "1.0.0",
  "environment": "development"
}
```

### `GET /model/info`

Returns model version, type, supported feature names, thresholds, calibration caveat, training configuration, and global SHAP summary.

### `GET /model/performance`

Returns the genuine artifact-bundled validation and one-time test metrics, confusion matrices, calibration diagnostics, and validation model-comparison records.

### `POST /predict`

Scores and stores one prediction.

Response status: `201 Created`.

```json
{
  "id": 1,
  "transaction_timestamp": "2026-01-01T12:00:00Z",
  "prediction": false,
  "fraud_probability": 0.0012904867762699723,
  "risk_category": "low",
  "model_version": "1.0.0",
  "created_at": "2026-01-01T12:00:01Z",
  "explanation": [
    {
      "feature": "V14",
      "contribution": -1.5420726537704468,
      "direction": "decreases_risk"
    }
  ]
}
```

The response contains all 30 ranked SHAP contributions. The example above is abbreviated. Raw feature values are not stored in prediction history.

### `POST /predict/batch`

Accepts `{"transactions": [...]}` with 1–1,000 transactions.

```json
{
  "count": 2,
  "predictions": []
}
```

### `GET /transactions`

Query parameters:

| Parameter | Type | Description |
|---|---|---|
| `limit` | integer 1–100 | Page size |
| `offset` | integer ≥ 0 | Pagination offset |
| `prediction` | boolean | Filter by alert decision |
| `risk_category` | `low`, `medium`, `high` | Filter by risk band |
| `model_version` | string | Exact model version |
| `search` | string ≤ 100 chars | Exact numeric ID, or substring of risk/model version |

Returns `items`, `total`, `limit`, and `offset`. Raw input features and stored explanations are omitted from list responses.

### `GET /analytics/summary`

Returns total records, potential fraud count, legitimate count, mean score, risk-band distribution, recent predictions, and up to 14 days of daily activity.

### `GET /explain/global`

Returns the artifact’s global mean absolute and mean signed SHAP importance.

### `GET /explain/{transaction_id}`

Returns the stored local SHAP explanation:

```json
{
  "transaction_id": 1,
  "transaction_timestamp": "2026-01-01T12:00:00Z",
  "created_at": "2026-01-01T12:00:01Z",
  "model_version": "1.0.0",
  "prediction": false,
  "fraud_probability": 0.0012904867762699723,
  "risk_category": "low",
  "base_value_log_odds": 1.553465485572815,
  "units": "log-odds contribution toward the fraud class",
  "contributions": [],
  "caveat": "SHAP values describe how the model combined these inputs..."
}
```

Unknown IDs return `404`.

## Error format

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed. Check missing, extra, or invalid fields.",
    "details": [
      {
        "type": "missing",
        "loc": ["body", "v28"],
        "msg": "Field required"
      }
    ]
  }
}
```

Database outages return `503` with code `database_unavailable`; unexpected failures return a generic `500` without stack traces or internal details. Responses include an `X-Request-ID` header for support correlation.

## Risk semantics

- `fraud_probability` is an **uncalibrated model score**.
- `prediction` is true when the score meets the validation-selected threshold.
- `risk_category` is an operational band on the same score.
- SHAP values explain model behaviour and are not causal evidence.

## Useful commands

```powershell
# Health
Invoke-RestMethod http://localhost:8000/health

# Single prediction
Invoke-RestMethod -Method Post -Uri http://localhost:8000/predict `
  -ContentType application/json -Body (Get-Content scripts\example_transaction.json -Raw)

# History
Invoke-RestMethod "http://localhost:8000/transactions?limit=10&risk_category=high"

# Explanation
Invoke-RestMethod http://localhost:8000/explain/1
```