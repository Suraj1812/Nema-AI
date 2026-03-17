from pathlib import Path

import pandas as pd

from nema_ai.preprocessing import normalize_activity_dataframe
from nema_ai.recommender import RecommendationEngine
from nema_ai.training import dataframe_to_catalog_records, save_bundle, train_bundle


def test_recommender_returns_synthetic_and_source_backed_results(tmp_path: Path):
    dataframe = pd.DataFrame(
        [
            {
                "Visualization": "No",
                "Memory": "Yes",
                "Association": "No",
                "Reasoning": "No",
                "Age": "11-18",
                "Activity name": "Story Clues",
                "Activity description": "Read a short story and recall the key clues afterwards.",
                "Zone": "Yellow",
                "Time": "15-20 minutes",
            },
            {
                "Visualization": "No",
                "Memory": "Yes",
                "Association": "No",
                "Reasoning": "No",
                "Age": "11-18",
                "Activity name": "Sequence Recall",
                "Activity description": "Repeat an increasingly long sequence of numbers and words.",
                "Zone": "Green",
                "Time": "20 minutes",
            },
        ]
    )

    normalized = normalize_activity_dataframe(dataframe)
    catalog = dataframe_to_catalog_records(normalized)
    artifact_path = tmp_path / "bundle.joblib"
    save_bundle(train_bundle(catalog), artifact_path)

    engine = RecommendationEngine(artifact_path)
    results = engine.recommend(category="memory", zone="yellow", age_range="11-18", limit=2)

    assert len(results) == 2
    assert results[0]["zone"] == "yellow"
    assert any(result["name"] == "Story Clues" for result in results[1:])

