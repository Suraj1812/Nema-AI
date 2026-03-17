from __future__ import annotations

import logging

from flask import Flask

from .api import api_blueprint
from .bootstrap import bootstrap_project
from .config import Settings
from .db import Database
from .logging_config import configure_logging
from .recommender import RecommendationEngine
from .repository import ActivityRepository


LOGGER = logging.getLogger(__name__)


def create_app(settings: Settings = None) -> Flask:
    app_settings = settings or Settings.from_env()
    app_settings.ensure_directories()
    configure_logging(app_settings.log_level)

    if app_settings.auto_bootstrap:
        bootstrap_project(app_settings)

    database = Database(app_settings.database_url)
    if app_settings.create_schema_on_startup:
        database.create_schema()

    recommender = RecommendationEngine(app_settings.artifact_path)
    repository = ActivityRepository(database)

    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False
    app.extensions["settings"] = app_settings
    app.extensions["db"] = database
    app.extensions["recommender"] = recommender
    app.extensions["repository"] = repository
    app.register_blueprint(api_blueprint)

    LOGGER.info(
        "Application initialized in %s mode with dataset %s",
        app_settings.environment,
        app_settings.dataset_path,
    )
    return app

