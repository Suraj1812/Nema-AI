from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Sequence

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from .preprocessing import load_dataset, normalize_activity_dataframe


def dataframe_to_catalog_records(dataframe) -> List[Dict[str, object]]:
    records = []
    for item in dataframe.to_dict(orient="records"):
        record = dict(item)
        if record.get("min_age") is not None and not pd.isna(record["min_age"]):
            record["min_age"] = int(record["min_age"])
        else:
            record["min_age"] = None
        if record.get("max_age") is not None and not pd.isna(record["max_age"]):
            record["max_age"] = int(record["max_age"])
        else:
            record["max_age"] = None
        record["time_required"] = int(record["time_required"])
        record["materials_required"] = list(record["materials_required"])
        records.append(record)
    return records


def save_catalog(records: Sequence[Dict[str, object]], catalog_path: Path) -> None:
    catalog_path.parent.mkdir(parents=True, exist_ok=True)
    catalog_path.write_text(json.dumps(list(records), indent=2), encoding="utf-8")


def load_catalog(catalog_path: Path) -> List[Dict[str, object]]:
    return json.loads(catalog_path.read_text(encoding="utf-8"))


def train_bundle(catalog: Sequence[Dict[str, object]]) -> Dict[str, object]:
    if not catalog:
        raise ValueError("catalog is empty; cannot build recommendation artifacts")

    vectorizer = TfidfVectorizer(
        lowercase=True,
        stop_words="english",
        ngram_range=(1, 2),
        min_df=1,
        sublinear_tf=True,
    )
    matrix = vectorizer.fit_transform([record["search_text"] for record in catalog])
    return {
        "vectorizer": vectorizer,
        "matrix": matrix,
        "catalog": list(catalog),
    }


def save_bundle(bundle: Dict[str, object], artifact_path: Path) -> None:
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, artifact_path)


def load_bundle(artifact_path: Path) -> Dict[str, object]:
    return joblib.load(artifact_path)


def build_artifacts(dataset_path: Path, catalog_path: Path, artifact_path: Path) -> List[Dict[str, object]]:
    dataframe = load_dataset(str(dataset_path))
    normalized = normalize_activity_dataframe(dataframe)
    catalog = dataframe_to_catalog_records(normalized)
    save_catalog(catalog, catalog_path)
    save_bundle(train_bundle(catalog), artifact_path)
    return catalog
