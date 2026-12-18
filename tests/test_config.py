"""Environment configuration validation tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from api.config import PROJECT_ROOT, Settings


def test_artifact_path_resolves_version_directory() -> None:
    settings = Settings(model_artifact_dir="models", model_version="1.0.0")

    assert settings.artifact_path == PROJECT_ROOT / "models" / "v1.0.0"


def test_artifact_path_does_not_double_prefix_version(tmp_path: Path) -> None:
    settings = Settings(model_artifact_dir=str(tmp_path), model_version="v1.0.0")

    assert settings.artifact_path == tmp_path / "v1.0.0"


def test_cors_origins_are_trimmed_and_empty_entries_removed() -> None:
    settings = Settings(cors_origins=" http://a.test ,, http://b.test ")

    assert settings.cors_origin_list == ["http://a.test", "http://b.test"]


def test_risk_threshold_overrides_must_be_ordered() -> None:
    with pytest.raises(ValidationError, match="RISK_MEDIUM_THRESHOLD"):
        Settings(risk_medium_threshold=0.8, risk_high_threshold=0.7)


def test_unknown_environment_name_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(app_env="staging-typo")