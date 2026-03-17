from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from sklearn.metrics.pairwise import cosine_similarity

from .preprocessing import age_overlap_score, parse_age_label, normalize_zone
from .training import load_bundle


SYNTHETIC_TITLES = {
    "Memory": ["Recall Relay", "Story Snapshot", "Clue Keeper", "Sequence Sprint"],
    "Reasoning": ["Logic Lab", "Evidence Explorer", "Puzzle Strategy Sprint", "Scenario Solver"],
    "Visualization": ["Pattern Path Studio", "Mental Canvas Challenge", "Visual Quest", "Image Mapping Lab"],
    "Association": ["Link Builder Lab", "Connection Quest", "Category Bridge", "Idea Pairing Sprint"],
}


class RecommenderNotReadyError(RuntimeError):
    pass


class UnsupportedCategoryError(ValueError):
    pass


class RecommendationEngine:
    def __init__(self, artifact_path: Path):
        self.artifact_path = Path(artifact_path)
        self.vectorizer = None
        self.matrix = None
        self.catalog = []
        self.categories = []
        self.reload()

    def reload(self) -> None:
        if not self.artifact_path.exists():
            self.vectorizer = None
            self.matrix = None
            self.catalog = []
            self.categories = []
            return

        bundle = load_bundle(self.artifact_path)
        self.vectorizer = bundle["vectorizer"]
        self.matrix = bundle["matrix"]
        self.catalog = list(bundle["catalog"])
        self.categories = sorted({record["category"] for record in self.catalog})

    def is_ready(self) -> bool:
        return bool(self.vectorizer is not None and self.catalog)

    def recommend(
        self,
        category: str,
        zone: Optional[str] = None,
        age_range: Optional[str] = None,
        limit: int = 5,
    ) -> List[Dict[str, object]]:
        if not self.is_ready():
            raise RecommenderNotReadyError("recommendation artifacts are not available")

        normalized_category = self._resolve_category(category)
        zone_value = normalize_zone(zone) if zone else None
        age_min, age_max, age_label = (None, None, None)
        if age_range:
            age_min, age_max, age_label = parse_age_label(age_range)

        query_text = " ".join(
            value for value in [normalized_category, zone_value or "", age_label or ""] if value
        )
        similarities = cosine_similarity(
            self.vectorizer.transform([query_text]),
            self.matrix,
        ).ravel()

        scored_records: List[Tuple[float, Dict[str, object]]] = []
        for index, record in enumerate(self.catalog):
            if record["category"] != normalized_category:
                continue

            score = float(similarities[index]) + 1.0
            if zone_value:
                score += 0.2 if record["zone"] == zone_value else -0.05
            score += 0.3 * age_overlap_score(age_min, age_max, record["min_age"], record["max_age"])
            scored_records.append((score, record))

        scored_records.sort(key=lambda item: item[0], reverse=True)
        unique_ranked = self._deduplicate(scored_records)
        top_records = [record for _, record in unique_ranked[: max(limit, 2)]]
        if not top_records:
            return []

        recommendations = []
        synthetic = self._build_synthetic_activity(
            category=normalized_category,
            zone=zone_value or top_records[0]["zone"],
            age_label=age_label or top_records[0]["age_range"],
            seeds=top_records[:2],
        )
        recommendations.append(synthetic)

        for record in top_records:
            if len(recommendations) >= limit:
                break
            recommendations.append(self._public_record(record))

        return recommendations[:limit]

    def _resolve_category(self, category: str) -> str:
        lookup = {item.lower(): item for item in self.categories}
        normalized = category.strip().lower()
        if normalized not in lookup:
            raise UnsupportedCategoryError(
                "category '{0}' is not supported. Supported categories: {1}".format(
                    category,
                    ", ".join(self.categories),
                )
            )
        return lookup[normalized]

    def _deduplicate(
        self, scored_records: Sequence[Tuple[float, Dict[str, object]]]
    ) -> List[Tuple[float, Dict[str, object]]]:
        seen = set()
        unique = []
        for score, record in scored_records:
            key = (record["name"].strip().lower(), record["zone"], record["age_range"])
            if key in seen:
                continue
            seen.add(key)
            unique.append((score, record))
        return unique

    def _public_record(self, record: Dict[str, object]) -> Dict[str, object]:
        return {
            "name": record["name"],
            "description": record["description"],
            "instructions": record["instructions"],
            "materials_required": record["materials_required"],
            "time_required": record["time_required"],
            "zone": record["zone"],
            "objective": record["objective"],
        }

    def _build_synthetic_activity(
        self,
        category: str,
        zone: str,
        age_label: str,
        seeds: Sequence[Dict[str, object]],
    ) -> Dict[str, object]:
        title_choices = SYNTHETIC_TITLES.get(category, ["Cognitive Skills Studio"])
        seed_signature = "".join(seed["source_id"] for seed in seeds)
        title = title_choices[sum(ord(char) for char in seed_signature) % len(title_choices)]

        seed_names = ", ".join(seed["name"] for seed in seeds)
        materials = sorted(
            {
                material
                for seed in seeds
                for material in seed["materials_required"]
            }
        )
        average_time = round(sum(seed["time_required"] for seed in seeds) / float(len(seeds)))

        description = (
            "A blended {0} activity inspired by {1}, adapted for the {2} zone and the {3} age range."
        ).format(category.lower(), seed_names, zone, age_label)
        instructions = (
            "1. Introduce the challenge and connect it to a real-world example the participant can relate to. "
            "2. Combine a short warm-up with one main round that asks the participant to use {0} skills actively. "
            "3. Adjust the difficulty mid-session so the activity stays engaging without becoming frustrating. "
            "4. End with a quick reflection on which strategy helped most and what to try next time."
        ).format(category.lower())
        objective = (
            "Provide a fresh, realistic way to strengthen {0} skills while matching the requested support level and age band."
        ).format(category.lower())

        return {
            "name": "{0} {1}".format(zone.capitalize(), title),
            "description": description,
            "instructions": instructions,
            "materials_required": materials,
            "time_required": int(max(average_time, 10)),
            "zone": zone,
            "objective": objective,
        }

    def response_metadata(
        self,
        category: str,
        zone: Optional[str],
        age_range: Optional[str],
        returned: int,
    ) -> Dict[str, object]:
        return {
            "category": category,
            "zone": zone,
            "age_range": age_range,
            "returned": returned,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "strategy": "hybrid semantic retrieval and deterministic synthesis",
        }

