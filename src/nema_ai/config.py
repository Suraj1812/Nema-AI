from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    return int(value.strip())


@dataclass(frozen=True)
class Settings:
    app_name: str = "Nema AI Cognitive Activity Recommendation System"
    environment: str = "development"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    database_url: str = f"sqlite:///{REPO_ROOT / 'instance' / 'nema_ai.db'}"
    dataset_path: Path = REPO_ROOT / "data" / "raw" / "Dataset.xlsx"
    catalog_path: Path = REPO_ROOT / "data" / "processed" / "catalog.json"
    artifact_path: Path = REPO_ROOT / "artifacts" / "recommendation_model.joblib"
    default_limit: int = 5
    max_limit: int = 10
    auto_bootstrap: bool = True
    create_schema_on_startup: bool = True
    log_level: str = "INFO"
    request_log_enabled: bool = True

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            environment=os.getenv("NEMA_ENVIRONMENT", "development"),
            debug=_env_bool("NEMA_DEBUG", False),
            host=os.getenv("NEMA_HOST", "0.0.0.0"),
            port=_env_int("NEMA_PORT", 8000),
            database_url=os.getenv(
                "NEMA_DATABASE_URL",
                f"sqlite:///{REPO_ROOT / 'instance' / 'nema_ai.db'}",
            ),
            dataset_path=Path(
                os.getenv(
                    "NEMA_DATASET_PATH",
                    str(REPO_ROOT / "data" / "raw" / "Dataset.xlsx"),
                )
            ),
            catalog_path=Path(
                os.getenv(
                    "NEMA_CATALOG_PATH",
                    str(REPO_ROOT / "data" / "processed" / "catalog.json"),
                )
            ),
            artifact_path=Path(
                os.getenv(
                    "NEMA_ARTIFACT_PATH",
                    str(REPO_ROOT / "artifacts" / "recommendation_model.joblib"),
                )
            ),
            default_limit=_env_int("NEMA_DEFAULT_LIMIT", 5),
            max_limit=_env_int("NEMA_MAX_LIMIT", 10),
            auto_bootstrap=_env_bool("NEMA_AUTO_BOOTSTRAP", True),
            create_schema_on_startup=_env_bool("NEMA_CREATE_SCHEMA_ON_STARTUP", True),
            log_level=os.getenv("NEMA_LOG_LEVEL", "INFO"),
            request_log_enabled=_env_bool("NEMA_REQUEST_LOG_ENABLED", True),
        )

    def ensure_directories(self) -> None:
        self.dataset_path.parent.mkdir(parents=True, exist_ok=True)
        self.catalog_path.parent.mkdir(parents=True, exist_ok=True)
        self.artifact_path.parent.mkdir(parents=True, exist_ok=True)
        if self.database_url.startswith("sqlite:///"):
            sqlite_path = Path(self.database_url.replace("sqlite:///", "", 1))
            sqlite_path.parent.mkdir(parents=True, exist_ok=True)

