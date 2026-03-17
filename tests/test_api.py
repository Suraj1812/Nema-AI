from pathlib import Path

import pandas as pd

from nema_ai.app import create_app
from nema_ai.config import Settings
from nema_ai.preprocessing import normalize_activity_dataframe
from nema_ai.training import dataframe_to_catalog_records, save_catalog, save_bundle, train_bundle


def build_test_app(tmp_path: Path):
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
                "Memory": "No",
                "Association": "No",
                "Reasoning": "Yes",
                "Age": "11-18",
                "Activity name": "Logic Ladder",
                "Activity description": "Solve reasoning prompts that build in complexity each round.",
                "Zone": "Green",
                "Time": "20 minutes",
            },
        ]
    )

    normalized = normalize_activity_dataframe(dataframe)
    catalog = dataframe_to_catalog_records(normalized)
    catalog_path = tmp_path / "catalog.json"
    artifact_path = tmp_path / "bundle.joblib"
    save_catalog(catalog, catalog_path)
    save_bundle(train_bundle(catalog), artifact_path)

    settings = Settings(
        environment="test",
        debug=True,
        database_url="sqlite:///{0}".format(tmp_path / "test.db"),
        dataset_path=tmp_path / "Dataset.xlsx",
        catalog_path=catalog_path,
        artifact_path=artifact_path,
        default_limit=3,
        max_limit=5,
        auto_bootstrap=False,
        create_schema_on_startup=True,
        log_level="INFO",
        request_log_enabled=True,
    )
    return create_app(settings)


def test_recommendations_endpoint_returns_json_payload(tmp_path: Path):
    app = build_test_app(tmp_path)
    client = app.test_client()

    response = client.get("/api/v1/recommendations?category=memory&zone=yellow&age_range=11-18")

    assert response.status_code == 200
    payload = response.get_json()
    assert "activities" in payload
    assert "metadata" in payload
    assert payload["activities"][0]["zone"] == "yellow"


def test_recommendations_endpoint_validates_category(tmp_path: Path):
    app = build_test_app(tmp_path)
    client = app.test_client()

    response = client.get("/api/v1/recommendations")

    assert response.status_code == 400

