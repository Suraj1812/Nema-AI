from __future__ import annotations

import hashlib
import re
from typing import Dict, List, Optional, Tuple

import pandas as pd


CATEGORY_COLUMNS = ("Visualization", "Memory", "Association", "Reasoning")
SUPPORTED_ZONES = {"red", "yellow", "green"}
DEFAULT_MATERIALS_BY_CATEGORY = {
    "Memory": ["paper", "pen or pencil"],
    "Reasoning": ["prompt cards", "paper", "pen or pencil"],
    "Visualization": ["printed visual prompts", "paper", "colored pencils"],
    "Association": ["flash cards", "paper", "pen or pencil"],
}
OBJECTIVE_BY_CATEGORY = {
    "Memory": "Improve short-term recall, retention, and strategy use.",
    "Reasoning": "Strengthen problem-solving, logic, and decision-making.",
    "Visualization": "Improve pattern recognition, mental imagery, and spatial awareness.",
    "Association": "Strengthen conceptual linking, categorization, and retrieval cues.",
}


def clean_text(value: object) -> str:
    text = "" if value is None else str(value)
    return re.sub(r"\s+", " ", text).strip()


def normalize_zone(value: object) -> str:
    normalized = clean_text(value).lower()
    if normalized not in SUPPORTED_ZONES:
        raise ValueError("zone must be one of: red, yellow, green")
    return normalized


def parse_age_label(value: object) -> Tuple[Optional[int], Optional[int], str]:
    raw = clean_text(value)
    if not raw:
        return None, None, "all"

    plus_match = re.match(r"^\s*(\d+)\s*\+\s*$", raw)
    if plus_match:
        minimum = int(plus_match.group(1))
        return minimum, None, "{0}+".format(minimum)

    numbers = [int(match) for match in re.findall(r"\d+", raw)]
    if not numbers:
        raise ValueError("unable to parse age range: {0}".format(raw))
    if len(numbers) == 1:
        return numbers[0], numbers[0], str(numbers[0])

    minimum, maximum = numbers[0], numbers[1]
    if minimum > maximum:
        minimum, maximum = maximum, minimum
    return minimum, maximum, "{0}-{1}".format(minimum, maximum)


def parse_duration_minutes(value: object) -> int:
    raw = clean_text(value).lower()
    if not raw:
        return 20

    numbers = [int(match) for match in re.findall(r"\d+", raw)]
    if not numbers:
        return 20

    multiplier = 60 if "hour" in raw else 1
    if len(numbers) == 1:
        duration = numbers[0] * multiplier
    else:
        average = sum(numbers[:2]) / 2.0
        duration = round(average * multiplier)

    return max(int(duration), 5)


def _truthy_flag(value: object) -> bool:
    return clean_text(value).lower() in {"yes", "y", "true", "1"}


def detect_category(row: pd.Series) -> Optional[str]:
    for category in CATEGORY_COLUMNS:
        if _truthy_flag(row.get(category)):
            return category
    return None


def build_materials(name: str, description: str, category: str) -> List[str]:
    materials = set(DEFAULT_MATERIALS_BY_CATEGORY.get(category, ["paper", "pen or pencil"]))
    text = "{0} {1}".format(name, description).lower()

    keyword_map = {
        "cards": ["card", "flash", "matching", "deck"],
        "story prompts": ["story", "narrative", "mystery", "book", "read"],
        "timer": ["timed", "speed", "minute", "challenge", "sprint"],
        "whiteboard": ["group", "team", "discussion", "brainstorm"],
        "puzzle pieces": ["puzzle", "maze", "pattern", "sequence"],
    }

    for material, keywords in keyword_map.items():
        if any(keyword in text for keyword in keywords):
            materials.add(material)

    return sorted(materials)


def build_instructions(name: str, description: str, zone: str) -> str:
    base_focus = {
        "red": "Keep the pace gentle and provide cues whenever the participant needs support.",
        "yellow": "Increase the challenge gradually and add a quick reflection after each round.",
        "green": "Encourage strategy discussion and add a timed or competitive twist to raise the difficulty.",
    }
    lead_sentence = description.split(".")[0].strip()
    if not lead_sentence:
        lead_sentence = "Explain the activity and demonstrate the first round."

    steps = [
        "1. Introduce {0} and explain the goal in clear, age-appropriate language.".format(name),
        "2. Set up the materials and walk through one example using this prompt: {0}.".format(lead_sentence),
        "3. Run the activity for focused rounds, observing how the participant responds and adapts.",
        "4. {0}".format(base_focus.get(zone, base_focus["yellow"])),
        "5. Close with a short recap of what strategy or memory cue worked best.",
    ]
    return " ".join(steps)


def build_objective(category: str, description: str) -> str:
    base = OBJECTIVE_BY_CATEGORY.get(category, "Support cognitive flexibility and sustained engagement.")
    text = description.lower()

    if "attention" in text:
        return "{0} It also promotes sustained attention.".format(base)
    if "problem" in text or "logic" in text:
        return "{0} It also reinforces analytical thinking.".format(base)
    if "visual" in text or "pattern" in text:
        return "{0} It also improves visual discrimination.".format(base)
    return base


def build_search_text(record: Dict[str, object]) -> str:
    parts = [
        str(record["category"]),
        str(record["name"]),
        str(record["description"]),
        str(record["zone"]),
        str(record["age_range"]),
        str(record["objective"]),
    ]
    return " ".join(parts)


def load_dataset(dataset_path: str) -> pd.DataFrame:
    return pd.read_excel(dataset_path, engine="openpyxl")


def normalize_activity_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    working = df.copy()
    working = working.loc[:, ~working.columns.astype(str).str.startswith("Unnamed")]
    working.columns = [clean_text(column) for column in working.columns]

    required_columns = list(CATEGORY_COLUMNS) + [
        "Age",
        "Activity name",
        "Activity description",
        "Zone",
        "Time",
    ]
    missing = [column for column in required_columns if column not in working.columns]
    if missing:
        raise ValueError("dataset is missing required columns: {0}".format(", ".join(missing)))

    working["category"] = working.apply(detect_category, axis=1)
    working["name"] = working["Activity name"].map(clean_text)
    working["description"] = working["Activity description"].map(clean_text)
    working["zone"] = working["Zone"].map(normalize_zone)

    age_parts = working["Age"].map(parse_age_label)
    working["min_age"] = age_parts.map(lambda item: item[0])
    working["max_age"] = age_parts.map(lambda item: item[1])
    working["age_range"] = age_parts.map(lambda item: item[2])
    working["time_required"] = working["Time"].map(parse_duration_minutes)

    working = working[
        working["category"].notna()
        & working["name"].astype(bool)
        & working["description"].astype(bool)
    ].copy()

    working["materials_required"] = working.apply(
        lambda row: build_materials(row["name"], row["description"], row["category"]),
        axis=1,
    )
    working["instructions"] = working.apply(
        lambda row: build_instructions(row["name"], row["description"], row["zone"]),
        axis=1,
    )
    working["objective"] = working.apply(
        lambda row: build_objective(row["category"], row["description"]),
        axis=1,
    )
    working["source_id"] = working.apply(
        lambda row: hashlib.sha1(
            "{0}|{1}|{2}|{3}|{4}".format(
                row["category"],
                row["name"],
                row["description"],
                row["zone"],
                row["age_range"],
            ).encode("utf-8")
        ).hexdigest(),
        axis=1,
    )
    working["search_text"] = working.apply(
        lambda row: build_search_text(
            {
                "category": row["category"],
                "name": row["name"],
                "description": row["description"],
                "zone": row["zone"],
                "age_range": row["age_range"],
                "objective": row["objective"],
            }
        ),
        axis=1,
    )

    columns = [
        "source_id",
        "category",
        "name",
        "description",
        "instructions",
        "materials_required",
        "time_required",
        "zone",
        "objective",
        "age_range",
        "min_age",
        "max_age",
        "search_text",
    ]
    return working[columns].reset_index(drop=True)


def age_overlap_score(
    request_min: Optional[int],
    request_max: Optional[int],
    item_min: Optional[int],
    item_max: Optional[int],
) -> float:
    if request_min is None and request_max is None:
        return 0.0

    request_low = 0 if request_min is None else request_min
    request_high = 120 if request_max is None else request_max
    item_low = 0 if item_min is None else item_min
    item_high = 120 if item_max is None else item_max

    overlap = max(0, min(request_high, item_high) - max(request_low, item_low) + 1)
    if overlap == 0:
        return -0.08

    union = max(request_high, item_high) - min(request_low, item_low) + 1
    return overlap / union

