"""Configuration centralisée, lue depuis les variables d'environnement (.env)."""
from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]  # dossier backend/
DEV_ADMIN_PASSWORD = "Humanity2046!Temp"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(BASE_DIR / ".env", BASE_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "HUMANITY 2046 API"
    environment: str = "development"  # development | production | test

    # Base de données : SQLite par défaut, PostgreSQL possible
    database_url: str = f"sqlite:///{(BASE_DIR / 'humanity2046.db').as_posix()}"

    # Sécurité
    secret_key: str = Field(default="dev-only-change-me-please-0123456789abcdef", min_length=32)
    access_token_minutes: int = 60 * 8
    cookie_name: str = "h2046_session"
    cookie_secure: bool = False  # True en production (HTTPS)
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Compte administrateur de développement (créé par le seed)
    admin_email: str = "admin@humanity2046.org"
    admin_initial_password: str = DEV_ADMIN_PASSWORD

    # Téléversements
    upload_dir: Path = BASE_DIR / "uploads"
    max_upload_bytes: int = 2 * 1024 * 1024  # 2 Mo

    # Limites
    login_max_attempts: int = 5
    login_lock_minutes: int = 15
    rate_limit_enabled: bool = True

    # IA facultative (côté serveur uniquement)
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-opus-5-5"

    # Frontend compilé (dossier dist de Vite) servi par l'API : déploiement en un seul service.
    # Laissé vide en développement (Vite sert le frontend) et avec Docker Compose (nginx).
    frontend_dist: Path | None = None

    @field_validator("database_url")
    @classmethod
    def _normalize_database_url(cls, v: str) -> str:
        # Les hébergeurs (Render, Heroku…) fournissent « postgres:// » ou « postgresql:// » :
        # on impose le pilote psycopg 3 installé par requirements-postgres.txt.
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    def check_production(self) -> None:
        """Refuse de démarrer en production avec des secrets publiés dans le code source."""
        if not self.is_production:
            return
        if self.secret_key.startswith("dev-only"):
            raise RuntimeError("SECRET_KEY doit être défini en production.")
        if self.admin_initial_password == DEV_ADMIN_PASSWORD:
            raise RuntimeError(
                "ADMIN_INITIAL_PASSWORD doit être défini en production : le mot de passe de "
                "développement figure dans le code source public."
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()
