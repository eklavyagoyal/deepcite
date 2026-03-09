# Local Runbook

## Backend

```bash
cd backend
../.venv/bin/alembic upgrade head
../.venv/bin/uvicorn app.main:app --reload --port 8000
```

## Frontend

```bash
cd frontend
npm run dev
```

## Notes

- Backend expects `DATABASE_URL` to point at a `Postgres` instance with `pgvector`.
- If `LLM_API_KEY` and `EMBEDDING_API_KEY` are omitted, the backend uses deterministic fallback logic suitable for local testing.

