from __future__ import annotations

import logging
from typing import Dict, List

from .config import Settings
from .db import Database
from .repository import ActivityRepository
from .training import build_artifacts, load_catalog


LOGGER = logging.getLogger(__name__)


def bootstrap_project(settings: Settings) -> List[Dict[str, object]]:
    settings.ensure_directories()

    if not settings.dataset_path.exists():
        raise FileNotFoundError(
            "dataset not found at {0}. Place Dataset.xlsx there or override NEMA_DATASET_PATH.".format(
                settings.dataset_path
            )
        )

    if not settings.catalog_path.exists() or not settings.artifact_path.exists():
        LOGGER.info("Building recommendation artifacts from %s", settings.dataset_path)
        catalog = build_artifacts(
            dataset_path=settings.dataset_path,
            catalog_path=settings.catalog_path,
            artifact_path=settings.artifact_path,
        )
    else:
        catalog = load_catalog(settings.catalog_path)

    database = Database(settings.database_url)
    database.create_schema()
    repository = ActivityRepository(database)
    repository.upsert_catalog(catalog)
    return catalog

