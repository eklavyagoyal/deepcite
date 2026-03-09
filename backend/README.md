# Backend

FastAPI service for ingestion, retrieval, grounded answering, and citation mapping.

## Run

```bash
../.venv/bin/uvicorn app.main:app --reload --port 8000
```

## Migrations

```bash
../.venv/bin/alembic upgrade head
```

