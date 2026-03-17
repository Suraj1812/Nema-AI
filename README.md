# Nema AI Cognitive Activity Recommendation System

Production-ready Flask service that ingests the provided Excel dataset, normalizes cognitive activity records, stores them in PostgreSQL, and serves personalized activity recommendations through a REST API.

## What is included

- A repeatable data pipeline that reads `data/raw/Dataset.xlsx`, cleans the workbook, derives missing fields, and builds recommendation artifacts.
- A hybrid recommender that combines semantic retrieval with deterministic activity synthesis for realistic, request-aware suggestions.
- A Flask API with validation, health checks, structured logging, and request persistence.
- PostgreSQL-ready persistence via SQLAlchemy, plus SQLite support for fast local development and tests.
- Docker and Docker Compose setup for end-to-end local deployment.
- Pytest coverage for preprocessing, recommendation ranking, and the API surface.

## Architecture

```text
Dataset.xlsx
  -> normalization pipeline
  -> processed catalog JSON
  -> TF-IDF recommendation artifact
  -> PostgreSQL activity catalog
  -> Flask API
  -> JSON recommendations
```

## Data model decisions

- The source workbook uses category flag columns (`Visualization`, `Memory`, `Association`, `Reasoning`) plus `Age`, `Activity name`, `Activity description`, `Zone`, and `Time`.
- Trailing unnamed Excel columns are ignored automatically.
- Zone values are normalized to `red`, `yellow`, and `green`.
- Age values are parsed into `min_age`, `max_age`, and a normalized `age_range`.
- Missing API fields such as `instructions`, `materials_required`, and `objective` are generated deterministically from the source activity text so the output is consistent and testable.

## Quick start

1. Create a virtual environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies.

```bash
pip install -r requirements-dev.txt
```

3. Configure the environment.

```bash
cp .env.example .env
```

4. Build artifacts and seed the database.

```bash
export PYTHONPATH=src
python -m nema_ai.cli bootstrap
```

5. Run the API locally.

```bash
export PYTHONPATH=src
flask --app nema_ai.wsgi run --host 0.0.0.0 --port 8000
```

## Docker workflow

```bash
docker compose up --build
```

This starts:

- PostgreSQL on port `5432`
- The Flask API on port `8000`

The container entrypoint bootstraps the dataset, builds artifacts, seeds the database, and then launches Gunicorn.

## CLI commands

```bash
export PYTHONPATH=src
python -m nema_ai.cli build-artifacts
python -m nema_ai.cli seed-db
python -m nema_ai.cli bootstrap
```

## API

### `GET /api/v1/recommendations`

Query parameters:

- `category` required
- `zone` optional
- `age_range` optional
- `limit` optional, defaults to `5`, max `10`

Example:

```bash
curl "http://localhost:8000/api/v1/recommendations?category=memory&zone=green&age_range=11-18"
```

Example response:

```json
{
  "activities": [
    {
      "name": "Green Recall Relay",
      "description": "A blended memory activity inspired by Story Clues, Sequence Recall, adapted for the green zone and the 11-18 age range.",
      "instructions": "1. Introduce the challenge and connect it to a real-world example the participant can relate to. 2. Combine a short warm-up with one main round that asks the participant to use memory skills actively. 3. Adjust the difficulty mid-session so the activity stays engaging without becoming frustrating. 4. End with a quick reflection on which strategy helped most and what to try next time.",
      "materials_required": ["cards", "paper", "pen or pencil", "story prompts", "timer"],
      "time_required": 19,
      "zone": "green",
      "objective": "Provide a fresh, realistic way to strengthen memory skills while matching the requested support level and age band."
    }
  ],
  "metadata": {
    "category": "memory",
    "zone": "green",
    "age_range": "11-18",
    "returned": 5,
    "generated_at": "2026-03-17T00:00:00+00:00",
    "strategy": "hybrid semantic retrieval and deterministic synthesis"
  }
}
```

### Health endpoints

- `GET /health/live`
- `GET /health/ready`

## Testing

```bash
export PYTHONPATH=src
pytest
```

## Production notes

- Use `NEMA_DATABASE_URL` to point the app to PostgreSQL in staging or production.
- Keep `NEMA_AUTO_BOOTSTRAP=true` only when the dataset is mounted and artifact rebuilds are acceptable on startup.
- For larger datasets, move artifact building to a dedicated batch job and mount the generated `catalog.json` and `.joblib` artifact into the runtime image.
- Request payloads and responses are logged to the `recommendation_requests` table for auditability.

