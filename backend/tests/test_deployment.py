"""Configuration de production et service du frontend compilé (déploiement en un seul service)."""
import importlib

import pytest
from fastapi.testclient import TestClient

from app.core.config import DEV_ADMIN_PASSWORD, Settings

STRONG = "x" * 48


def test_postgres_url_uses_psycopg3():
    assert Settings(database_url="postgres://u:p@h/db").database_url == "postgresql+psycopg://u:p@h/db"
    assert Settings(database_url="postgresql://u:p@h/db").database_url == "postgresql+psycopg://u:p@h/db"
    assert Settings(database_url="postgresql+psycopg://u:p@h/db").database_url == "postgresql+psycopg://u:p@h/db"
    assert Settings(database_url="sqlite:///x.db").database_url == "sqlite:///x.db"


def test_production_refuses_published_secrets():
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        Settings(environment="production").check_production()
    with pytest.raises(RuntimeError, match="ADMIN_INITIAL_PASSWORD"):
        Settings(environment="production", secret_key=STRONG, admin_initial_password=DEV_ADMIN_PASSWORD).check_production()
    Settings(environment="production", secret_key=STRONG, admin_initial_password="Un-Autre!Secret42").check_production()
    Settings(environment="development").check_production()  # aucun contrôle en développement


def test_serves_built_frontend(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path / "index.html").write_text("<!doctype html><title>HUMANITY 2046</title>")
    (tmp_path / "favicon.svg").write_text("<svg/>")
    monkeypatch.setenv("FRONTEND_DIST", str(tmp_path))

    from app.core import config
    config.get_settings.cache_clear()
    import app.main as main
    try:
        main = importlib.reload(main)
        client = TestClient(main.app)
        assert "HUMANITY 2046" in client.get("/salles/technologies-ia").text   # route de l'application monopage
        assert client.get("/assets/app.js").text == "console.log(1)"
        assert client.get("/favicon.svg").text == "<svg/>"
        assert client.get("/api/health").json() == {"status": "ok"}
        assert client.get("/api/inexistant").status_code == 404                # pas de repli sur index.html
        assert "HUMANITY 2046" in client.get("/../../etc/passwd").text          # pas de sortie du dossier
    finally:
        monkeypatch.delenv("FRONTEND_DIST")
        config.get_settings.cache_clear()
        importlib.reload(main)
