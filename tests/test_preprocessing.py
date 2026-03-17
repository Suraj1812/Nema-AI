import pandas as pd

from nema_ai.preprocessing import normalize_activity_dataframe, parse_age_label, parse_duration_minutes


def test_parse_age_label_handles_ranges_and_plus():
    assert parse_age_label("11-18") == (11, 18, "11-18")
    assert parse_age_label("64+") == (64, None, "64+")


def test_parse_duration_minutes_handles_hours_and_ranges():
    assert parse_duration_minutes("15-20 minutes") == 18
    assert parse_duration_minutes("1 hour") == 60


def test_normalize_activity_dataframe_creates_production_fields():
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
            }
        ]
    )

    normalized = normalize_activity_dataframe(dataframe)
    record = normalized.to_dict(orient="records")[0]

    assert record["category"] == "Memory"
    assert record["zone"] == "yellow"
    assert record["age_range"] == "11-18"
    assert record["time_required"] == 18
    assert "materials_required" in record
    assert "instructions" in record
    assert "objective" in record
    assert "search_text" in record

