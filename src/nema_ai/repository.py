from __future__ import annotations

from typing import Dict, Sequence

from sqlalchemy import select

from .db import Database
from .models import Activity, RecommendationRequest


class ActivityRepository:
    def __init__(self, database: Database):
        self.database = database

    def upsert_catalog(self, catalog: Sequence[Dict[str, object]]) -> int:
        if not catalog:
            return 0

        source_ids = [item["source_id"] for item in catalog]
        with self.database.session() as session:
            existing = {
                activity.source_id: activity
                for activity in session.execute(
                    select(Activity).where(Activity.source_id.in_(source_ids))
                ).scalars()
            }

            for record in catalog:
                activity = existing.get(record["source_id"])
                if activity is None:
                    activity = Activity(source_id=record["source_id"])
                    session.add(activity)

                activity.category = record["category"]
                activity.name = record["name"]
                activity.description = record["description"]
                activity.instructions = record["instructions"]
                activity.materials_required = record["materials_required"]
                activity.time_required = record["time_required"]
                activity.zone = record["zone"]
                activity.objective = record["objective"]
                activity.age_range = record["age_range"]
                activity.min_age = record["min_age"]
                activity.max_age = record["max_age"]
                activity.search_text = record["search_text"]

        return len(catalog)

    def log_request(
        self,
        category: str,
        zone: str,
        age_range: str,
        limit: int,
        response_payload: Dict[str, object],
    ) -> None:
        with self.database.session() as session:
            session.add(
                RecommendationRequest(
                    category=category,
                    zone=zone,
                    age_range=age_range,
                    limit=limit,
                    response_payload=response_payload,
                )
            )

