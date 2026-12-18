"""Shared API test fixtures using the real trained artifact and a temp database."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.config import Settings
from api.main import create_app

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_DIR = PROJECT_ROOT / "models" / "v1.0.0"

# Real first row of the European credit-card dataset, used only as a test input.
LEGITIMATE_TRANSACTION = {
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
    "v28": -0.0210530534538215,
}

# A real fraudulent row from the dataset, used to exercise integration behavior.
FRAUDULENT_TRANSACTION = {
    "time": 406.0,
    "amount": 0.0,
    "v1": -2.3122265423263,
    "v2": 1.95199201064158,
    "v3": -1.60985073229769,
    "v4": 3.9979055875468,
    "v5": -0.522187864667764,
    "v6": -1.42654531920595,
    "v7": -2.53738730624579,
    "v8": 1.39165724829804,
    "v9": -2.77008927719433,
    "v10": -2.77227214465915,
    "v11": 3.20203320709635,
    "v12": -2.89990738849473,
    "v13": -0.595221881324605,
    "v14": -4.28925378244217,
    "v15": 0.389724120274487,
    "v16": -1.14074717980657,
    "v17": -2.83005567450437,
    "v18": -0.0168224681808257,
    "v19": 0.416955705037907,
    "v20": 0.126910559061474,
    "v21": 0.517232370861764,
    "v22": -0.0350493686052974,
    "v23": -0.465211076182388,
    "v24": 0.320198198514526,
    "v25": 0.0445191674731724,
    "v26": 0.177839798284401,
    "v27": 0.261145002567677,
    "v28": -0.143275874698919,
}


def make_settings(tmp_path: Path, *, model_dir: Path = PROJECT_ROOT / "models") -> Settings:
    """Build isolated settings for a temporary SQLite database."""

    return Settings(
        app_env="test",
        log_level="WARNING",
        database_url=f"sqlite:///{tmp_path / 'test_yechufraud.db'}",
        model_artifact_dir=str(model_dir),
        model_version="1.0.0",
        cors_origins="http://localhost:5173",
        prediction_threshold=None,
        risk_medium_threshold=None,
        risk_high_threshold=None,
    )


@pytest.fixture()
def client(tmp_path: Path) -> Generator[TestClient, None, None]:
    if not (ARTIFACT_DIR / "model.joblib").is_file():
        pytest.skip("Train the model artifacts before running integration tests.")
    app = create_app(make_settings(tmp_path))
    with TestClient(app) as test_client:
        yield test_client