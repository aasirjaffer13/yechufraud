"""Integration tests for health, prediction, validation, history, and analytics."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from tests.conftest import FRAUDULENT_TRANSACTION, LEGITIMATE_TRANSACTION


def test_health_reports_loaded_model_and_database(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["model_loaded"] is True
    assert response.json()["database_connected"] is True
    assert response.json()["database_initialized"] is True


def test_model_info_lists_all_features_and_thresholds(client: TestClient) -> None:
    response = client.get("/model/info")

    assert response.status_code == 200
    body = response.json()
    assert body["feature_count"] == 30
    assert body["features"][0] == "Time"
    assert body["features"][-1] == "Amount"
    assert 0 < body["prediction_threshold"] <= 1
    assert body["risk_thresholds"]["medium"] < body["risk_thresholds"]["high"]
    assert "mean_absolute_shap" in body["global_explanation"]


def test_predict_persists_result_and_returns_explanation(client: TestClient) -> None:
    response = client.post("/predict", json=LEGITIMATE_TRANSACTION)

    assert response.status_code == 201
    body = response.json()
    assert 0.0 <= body["fraud_probability"] <= 1.0
    assert body["risk_category"] in {"low", "medium", "high"}
    assert isinstance(body["prediction"], bool)
    assert len(body["explanation"]) == 30
    assert all("feature" in item and "contribution" in item for item in body["explanation"])

    history = client.get("/transactions").json()
    assert history["total"] == 1
    assert history["items"][0]["id"] == body["id"]
    assert "explanation" not in history["items"][0]


def test_fraud_like_input_can_be_explained(client: TestClient) -> None:
    response = client.post("/predict", json=FRAUDULENT_TRANSACTION)
    assert response.status_code == 201
    prediction = response.json()

    explanation = client.get(f"/explain/{prediction['id']}")
    assert explanation.status_code == 200
    body = explanation.json()
    assert body["transaction_id"] == prediction["id"]
    assert len(body["contributions"]) == 30
    assert body["units"].startswith("log-odds")
    assert "not evidence of causation" in body["caveat"]

    probability = body["fraud_probability"]
    margin = math.log(probability / (1 - probability))
    reconstructed = body["base_value_log_odds"] + sum(
        item["contribution"] for item in body["contributions"]
    )
    assert reconstructed == pytest.approx(margin, abs=1e-4)
    assert {item["direction"] for item in body["contributions"]} <= {
        "increases_risk",
        "decreases_risk",
    }


def test_same_input_produces_reproducible_probability(client: TestClient) -> None:
    first = client.post("/predict", json=LEGITIMATE_TRANSACTION).json()
    second = client.post("/predict", json=LEGITIMATE_TRANSACTION).json()

    assert first["fraud_probability"] == second["fraud_probability"]
    assert first["prediction"] == second["prediction"]
    assert first["id"] != second["id"]


def test_missing_feature_is_rejected(client: TestClient) -> None:
    payload = dict(LEGITIMATE_TRANSACTION)
    payload.pop("v28")
    response = client.post("/predict", json=payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_extra_feature_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/predict", json={**LEGITIMATE_TRANSACTION, "merchant_name": "not-allowed"}
    )
    assert response.status_code == 422


def test_negative_amount_and_non_finite_values_are_rejected(client: TestClient) -> None:
    negative = client.post("/predict", json={**LEGITIMATE_TRANSACTION, "amount": -1})
    non_finite = client.post("/predict", json={**LEGITIMATE_TRANSACTION, "v5": "Infinity"})

    assert negative.status_code == 422
    assert non_finite.status_code == 422


def test_validation_errors_do_not_echo_submitted_values(client: TestClient) -> None:
    marker = "private-marker-92741"
    response = client.post("/predict", json={**LEGITIMATE_TRANSACTION, "amount": marker})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert marker not in response.text
    assert all(set(detail) == {"type", "loc", "msg"} for detail in error["details"])


def test_security_headers_and_request_id(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "audit-request_42"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "audit-request_42"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["Cache-Control"] == "no-store"

    untrusted = client.get("/health", headers={"X-Request-ID": "bad id\nwith newline"})
    assert untrusted.headers["X-Request-ID"] != "bad id\nwith newline"
    assert len(untrusted.headers["X-Request-ID"]) == 36


def test_naive_timestamp_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/predict",
        json={**LEGITIMATE_TRANSACTION, "transaction_timestamp": "2026-01-01T12:00:00"},
    )
    assert response.status_code == 422


def test_batch_validation_and_prediction(client: TestClient) -> None:
    empty = client.post("/predict/batch", json={"transactions": []})
    assert empty.status_code == 422

    response = client.post(
        "/predict/batch",
        json={"transactions": [LEGITIMATE_TRANSACTION, FRAUDULENT_TRANSACTION]},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["count"] == 2
    assert len(body["predictions"]) == 2
    assert body["predictions"][0]["id"] < body["predictions"][1]["id"]


def test_history_filters_search_and_pagination(client: TestClient) -> None:
    created = client.post("/predict", json=FRAUDULENT_TRANSACTION).json()
    client.post("/predict", json=LEGITIMATE_TRANSACTION)

    by_search = client.get("/transactions", params={"search": str(created["id"])}).json()
    assert by_search["total"] == 1
    assert by_search["items"][0]["id"] == created["id"]

    by_risk = client.get(
        "/transactions", params={"risk_category": created["risk_category"]}
    ).json()
    assert by_risk["total"] >= 1

    paged = client.get("/transactions", params={"limit": 1, "offset": 1}).json()
    assert paged["total"] == 2
    assert len(paged["items"]) == 1


def test_analytics_summary_reflects_stored_predictions(client: TestClient) -> None:
    client.post("/predict", json=FRAUDULENT_TRANSACTION)
    client.post("/predict", json=LEGITIMATE_TRANSACTION)

    response = client.get("/analytics/summary")
    assert response.status_code == 200
    body = response.json()
    assert body["total_transactions"] == 2
    assert body["potential_fraud_count"] + body["legitimate_count"] == 2
    assert 0 <= body["average_fraud_probability"] <= 1
    assert {entry["category"] for entry in body["risk_distribution"]} == {
        "low",
        "medium",
        "high",
    }
    assert len(body["recent_predictions"]) == 2


def test_same_input_produces_probability_from_published_artifact(client: TestClient) -> None:
    from src.models.artifacts import load_model_bundle
    from src.preprocessing import FEATURE_COLUMNS
    import pandas as pd

    from tests.conftest import ARTIFACT_DIR

    model, _, _ = load_model_bundle(ARTIFACT_DIR)
    frame = pd.DataFrame(
        [{feature: LEGITIMATE_TRANSACTION[key] for key, feature in zip(
            ["time", *[f"v{index}" for index in range(1, 29)], "amount"],
            FEATURE_COLUMNS,
            strict=True,
        )}]
    )
    expected = float(model.predict_proba(frame)[:, 1][0])
    api_probability = client.post("/predict", json=LEGITIMATE_TRANSACTION).json()["fraud_probability"]

    assert api_probability == pytest.approx(expected, abs=1e-12)
    assert api_probability == pytest.approx(0.0012904867762699723, abs=1e-12)


def test_batch_over_limit_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/predict/batch", json={"transactions": [LEGITIMATE_TRANSACTION] * 1_001}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_history_search_uses_bound_parameters(client: TestClient) -> None:
    client.post("/predict", json=LEGITIMATE_TRANSACTION)
    response = client.get(
        "/transactions", params={"search": "' OR 1=1; DROP TABLE transaction_predictions;--"}
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert client.get("/transactions").json()["total"] == 1


def test_database_unavailability_degrades_health_and_prediction(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("api.routes.health.check_database_connection", lambda _engine: False)
    health = client.get("/health")
    assert health.status_code == 503
    assert health.json()["status"] == "unhealthy"
    assert health.json()["database_connected"] is False
    assert health.json()["database_initialized"] is False

    def fail_insert(self: object, payloads: list[dict]) -> list:
        del self, payloads
        raise SQLAlchemyError("simulated database outage")

    monkeypatch.setattr(
        "api.services.prediction_repository.PredictionRepository.add_many", fail_insert
    )
    prediction = client.post("/predict", json=LEGITIMATE_TRANSACTION)
    assert prediction.status_code == 503
    assert prediction.json()["error"]["code"] == "database_unavailable"
    assert "simulated database outage" not in prediction.text


def test_missing_explanation_and_prediction_return_404(client: TestClient) -> None:
    response = client.get("/explain/999999")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_global_explanation_uses_artifact_data(client: TestClient) -> None:
    response = client.get("/explain/global")

    assert response.status_code == 200
    body = response.json()
    assert body["model_version"] == "1.0.0"
    assert len(body["global_explanation"]["mean_absolute_shap"]) == 30


def test_model_performance_contains_real_evaluation_blocks(client: TestClient) -> None:
    response = client.get("/model/performance")

    assert response.status_code == 200
    body = response.json()
    assert body["validation"]["support"]["fraud"] == 71
    assert body["test"]["support"]["fraud"] == 71
    assert body["test"]["pr_auc"] > 0.5
    assert len(body["comparison"]) >= 4
    assert "calibration" in body["test"]


def test_api_contract_is_exposed(client: TestClient) -> None:
    schema = client.get("/openapi.json")

    assert schema.status_code == 200
    paths = schema.json()["paths"]
    for path in (
        "/health",
        "/model/info",
        "/predict",
        "/predict/batch",
        "/transactions",
        "/analytics/summary",
        "/explain/{transaction_id}",
    ):
        assert path in paths