"""Static deployment/configuration checks for container and reverse-proxy assets."""

from __future__ import annotations

from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_compose_requires_production_configuration_without_default_password() -> None:
    compose = yaml.safe_load((PROJECT_ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    services = compose["services"]

    assert set(services) == {"db", "backend", "frontend"}
    database_password = services["db"]["environment"]["POSTGRES_PASSWORD"]
    assert ":?" in database_password
    assert "yechufraud" not in database_password.split(":?")[-1]
    assert ":?" in services["backend"]["environment"]["CORS_ORIGINS"]
    assert ":?" in services["frontend"]["build"]["args"]["VITE_API_BASE_URL"]
    assert "postgres_data" in compose["volumes"]


def test_backend_image_copies_and_runs_migrations() -> None:
    dockerfile = (PROJECT_ROOT / "Dockerfile").read_text(encoding="utf-8")

    assert "COPY alembic.ini" in dockerfile
    assert "COPY migrations" in dockerfile
    assert "USER sentinel" in dockerfile
    assert "database_initialized" in dockerfile
    assert 'CMD ["uvicorn", "api.main:app"' in dockerfile


def test_nginx_has_spa_and_security_configuration() -> None:
    nginx = (PROJECT_ROOT / "frontend" / "nginx.conf").read_text(encoding="utf-8")

    assert "try_files $uri $uri/ /index.html;" in nginx
    for header in (
        "X-Content-Type-Options",
        "X-Frame-Options",
        "Referrer-Policy",
        "Permissions-Policy",
        "Cross-Origin-Opener-Policy",
    ):
        assert header in nginx


def test_production_environment_example_lists_required_values() -> None:
    production = (PROJECT_ROOT / ".env.production.example").read_text(encoding="utf-8")
    gitignore = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")

    for key in ("POSTGRES_PASSWORD", "CORS_ORIGINS", "PUBLIC_API_URL"):
        assert f"{key}=" in production
    assert ".env.*" in gitignore
    assert "!.env.*.example" in gitignore
    assert "\nmodels/*\n" not in gitignore