from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from .recommender import RecommenderNotReadyError, UnsupportedCategoryError
from .validation import RequestValidationError, validate_recommendation_query


api_blueprint = Blueprint("api", __name__)


@api_blueprint.get("/")
def root():
    settings = current_app.extensions["settings"]
    recommender = current_app.extensions["recommender"]
    return jsonify(
        {
            "service": settings.app_name,
            "version": "1.0.0",
            "supported_categories": recommender.categories,
        }
    )


@api_blueprint.get("/health/live")
def live():
    return jsonify({"status": "alive"}), 200


@api_blueprint.get("/health/ready")
def ready():
    db = current_app.extensions["db"]
    recommender = current_app.extensions["recommender"]
    db_ok = False
    try:
        db_ok = db.healthcheck()
    except Exception:
        db_ok = False

    recommender_ok = recommender.is_ready()
    status_code = 200 if db_ok and recommender_ok else 503
    return jsonify(
        {
            "status": "ready" if status_code == 200 else "degraded",
            "checks": {"database": db_ok, "recommender": recommender_ok},
        }
    ), status_code


@api_blueprint.get("/api/v1/recommendations")
def recommendations():
    settings = current_app.extensions["settings"]
    recommender = current_app.extensions["recommender"]
    repository = current_app.extensions["repository"]

    try:
        validated = validate_recommendation_query(
            request.args,
            default_limit=settings.default_limit,
            max_limit=settings.max_limit,
        )
        activities = recommender.recommend(**validated)
    except RequestValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except UnsupportedCategoryError as exc:
        return jsonify({"error": str(exc)}), 400
    except RecommenderNotReadyError as exc:
        return jsonify({"error": str(exc)}), 503

    payload = {
        "activities": activities,
        "metadata": recommender.response_metadata(
            category=validated["category"],
            zone=validated["zone"],
            age_range=validated["age_range"],
            returned=len(activities),
        ),
    }
    if settings.request_log_enabled:
        repository.log_request(
            category=validated["category"],
            zone=validated["zone"],
            age_range=validated["age_range"],
            limit=validated["limit"],
            response_payload=payload,
        )
    return jsonify(payload), 200

