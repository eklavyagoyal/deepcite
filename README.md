# Research Copilot

Research Copilot is a full-stack AI application that ingests PDFs, web pages, and Markdown notes, then answers questions with grounded citations and inspectable evidence snippets.

## Stack

- `FastAPI` backend
- `Next.js` frontend
- `Postgres` + `pgvector`
- local file storage for v1 source snapshots

## Project Structure

```text
research-copilot/
├── backend/
├── frontend/
├── docs/
├── scripts/
├── tests/
├── project_01.md
└── .env.example
```

## Local Development

1. Create a `.env` from `.env.example`.
2. Start `Postgres` with `pgvector` via Docker Compose.

```bash
docker compose up db -d
```

3. Start the backend:

```bash
cd backend
../.venv/bin/alembic upgrade head
../.venv/bin/uvicorn app.main:app --reload --port 8000
```

4. Start the frontend:

```bash
cd frontend
npm run dev
```

## Validation

Backend tests:

```bash
cd backend
../.venv/bin/pytest
```

Frontend production build:

```bash
cd frontend
npm run build
```

Seed eval harness:

```bash
.venv/bin/python scripts/run_eval.py
```

## Product Principles

- Use retrieval before generation.
- Prefer `insufficient evidence` over bluffing.
- Render every supported claim with source-backed citations.
- Preserve source traceability from ingestion to answer display.

