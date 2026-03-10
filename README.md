# DeepCite

Ingest PDFs, web pages, and Markdown notes, then ask grounded questions with page-level citations.

## Stack

- **Backend:** FastAPI, SQLAlchemy, Alembic, pgvector
- **Frontend:** Next.js (App Router, TypeScript), Tailwind CSS v4
- **Database:** Postgres with pgvector
- **AI:** OpenAI-compatible embeddings + LLM (configurable)

## Quick Start (Docker)

```bash
cp .env.example .env
# Add your EMBEDDING_API_KEY and LLM_API_KEY to .env

docker compose up --build
```

The frontend is available at `http://localhost:3000` and the API at `http://localhost:8000`.

## Local Development

1. Create `.env` from `.env.example` and fill in API keys.

2. Start Postgres:

```bash
docker compose up db -d
```

3. Backend:

```bash
cd backend
python -m venv ../.venv
../.venv/bin/pip install -e ".[dev]"
../.venv/bin/alembic upgrade head
../.venv/bin/uvicorn app.main:app --reload --port 8000
```

4. Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Project Structure

```
deepcite/
├── backend/         # FastAPI application
│   ├── app/         # Source code (api, services, models, utils)
│   ├── alembic/     # Database migrations
│   └── tests/       # Unit tests
├── frontend/        # Next.js application
│   └── src/         # Components, lib, app router
├── scripts/         # Evaluation harness
├── tests/           # Evaluation fixtures
└── docker-compose.yml
```

## Testing

```bash
cd backend
../.venv/bin/pytest
```

```bash
cd frontend
npm run build
```

## Product Principles

- Retrieval before generation.
- Prefer "insufficient evidence" over bluffing.
- Every claim links to source-backed citations.
- Source traceability from ingestion to answer display.
