from __future__ import annotations

from typing import Mapping, Optional

from .preprocessing import normalize_zone, parse_age_label


class RequestValidationError(ValueError):
    pass


def parse_limit(raw_value: Optional[str], default: int, maximum: int) -> int:
    if raw_value in (None, ""):
        return default

    try:
        limit = int(raw_value)
    except ValueError as exc:
        raise RequestValidationError("limit must be a valid integer") from exc

    if limit < 1 or limit > maximum:
        raise RequestValidationError("limit must be between 1 and {0}".format(maximum))
    return limit


def validate_recommendation_query(
    query: Mapping[str, str],
    default_limit: int,
    max_limit: int,
) -> dict:
    category = (query.get("category") or "").strip()
    zone = (query.get("zone") or "").strip() or None
    age_range = (query.get("age_range") or "").strip() or None

    if not category:
        raise RequestValidationError("category is required")
    if zone:
        try:
            zone = normalize_zone(zone)
        except ValueError as exc:
            raise RequestValidationError(str(exc)) from exc
    if age_range:
        try:
            parse_age_label(age_range)
        except ValueError as exc:
            raise RequestValidationError(str(exc)) from exc

    return {
        "category": category,
        "zone": zone,
        "age_range": age_range,
        "limit": parse_limit(query.get("limit"), default_limit, max_limit),
    }
