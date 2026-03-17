from __future__ import annotations

import argparse
import json

from .bootstrap import bootstrap_project
from .config import Settings
from .db import Database
from .repository import ActivityRepository
from .training import build_artifacts, load_catalog


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Nema AI administration commands")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("bootstrap", help="Build artifacts and seed the database")
    subparsers.add_parser("build-artifacts", help="Build model artifacts only")
    subparsers.add_parser("seed-db", help="Seed the database from the processed catalog")
    return parser


def run_bootstrap(settings: Settings) -> None:
    catalog = bootstrap_project(settings)
    print(json.dumps({"status": "ok", "seeded_records": len(catalog)}))


def run_build_artifacts(settings: Settings) -> None:
    catalog = build_artifacts(
        dataset_path=settings.dataset_path,
        catalog_path=settings.catalog_path,
        artifact_path=settings.artifact_path,
    )
    print(json.dumps({"status": "ok", "catalog_records": len(catalog)}))


def run_seed_db(settings: Settings) -> None:
    catalog = load_catalog(settings.catalog_path)
    database = Database(settings.database_url)
    database.create_schema()
    seeded = ActivityRepository(database).upsert_catalog(catalog)
    print(json.dumps({"status": "ok", "seeded_records": seeded}))


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    settings = Settings.from_env()
    settings.ensure_directories()

    if args.command == "bootstrap":
        run_bootstrap(settings)
    elif args.command == "build-artifacts":
        run_build_artifacts(settings)
    elif args.command == "seed-db":
        run_seed_db(settings)
    else:
        parser.error("unknown command")


if __name__ == "__main__":
    main()

