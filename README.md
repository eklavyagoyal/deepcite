<p align="center">
  <img src="docs/logo.svg" alt="DeepCite" width="100" height="100" />
</p>

<h1 align="center">DeepCite</h1>

<p align="center">
  <strong>Ingest documents. Ask questions. Get grounded answers with citations.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.12-blue?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Next.js-15-black?logo=next.js" alt="Next.js" />
  <img src="https://img.shields.io/badge/Ollama-local%20LLM-orange?logo=ollama" alt="Ollama" />
  <img src="https://img.shields.io/badge/docker-compose-2496ED?logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License" />
</p>

---

DeepCite is a self-hosted research assistant that ingests PDFs, web pages, and Markdown, then answers your questions using only the evidence in your library — with page-level citations you can verify.

It runs **entirely locally** with [Ollama](https://ollama.com) (no API keys needed), or can be pointed at OpenAI / any OpenAI-compatible provider.

## How It Works

```mermaid
graph LR
    A[📄 Upload PDFs, URLs, Markdown] --> B[Chunking & Embedding]
    B --> C[(Postgres + pgvector)]
    D[❓ Ask a Question] --> E[Semantic Retrieval]
    C --> E
    E --> F[LLM Synthesis]
    F --> G[✅ Grounded Answer + Citations]
```

1. **Ingest** — upload a PDF, paste a URL, or write Markdown. DeepCite parses, chunks, and embeds the content.
2. **Retrieve** — when you ask a question, hybrid search (semantic + lexical) finds the most relevant passages.
3. **Synthesize** — a local LLM reads the evidence and writes a coherent answer, citing specific chunks.
4. **Verify** — every claim links back to source text with page numbers, so you can check.

## Features

- **Zero-config local AI** — Ollama ships in Docker Compose; models download automatically on first run
- **PDF-aware parsing** — handles two-column layouts, headers/footers, and multilingual documents (German, etc.)
- **Hybrid retrieval** — combines vector similarity with lexical scoring for better recall
- **Structured citations** — every answer breaks down into verifiable claims with source links
- **Dark mode & theming** — light, dark, system modes with accent color presets
- **Web + Markdown ingestion** — not just PDFs; ingest any web page or Markdown note
- **OpenAI compatible** — swap in GPT-4, Claude, or any provider with one env var change

## Quick Start

```bash
git clone https://github.com/your-user/deepcite.git
cd deepcite
docker compose up --build
```

That's it. On first launch, Ollama downloads `nomic-embed-text` (embeddings) and `mistral` (LLM) — this takes a few minutes depending on your connection.

Once running:
- **Frontend** → [http://localhost:3000](http://localhost:3000)
- **API** → [http://localhost:8000](http://localhost:8000)
- **API docs** → [http://localhost:8000/docs](http://localhost:8000/docs)

### Using OpenAI Instead

Create a `.env` file from the example and uncomment the OpenAI lines:

```bash
cp .env.example .env
```

Then edit `.env` to set your OpenAI key and model preferences. See `.env.example` for details.

> **Note:** Switching between Ollama (768-dim) and OpenAI (1536-dim) embeddings requires a fresh database:
> `docker compose down -v && docker compose up --build`

## Local Development

**Prerequisites:** Python 3.12+, Node.js 18+, Docker (for Postgres)

```bash
# Start Postgres + Ollama
docker compose up db ollama ollama-pull -d

# Backend
cd backend
python -m venv ../.venv
../.venv/bin/pip install -e ".[dev]"
../.venv/bin/alembic upgrade head
../.venv/bin/uvicorn app.main:app --reload --port 8000

# Frontend (in a second terminal)
cd frontend
npm install
npm run dev
```

## Project Structure

```
deepcite/
├── backend/              # FastAPI application
│   ├── app/
│   │   ├── api/          # REST endpoints
│   │   ├── core/         # Config, database
│   │   ├── models/       # SQLAlchemy entities
│   │   ├── schemas/      # Pydantic models
│   │   ├── services/     # Ingestion, retrieval, answering
│   │   └── utils/        # Text processing helpers
│   ├── alembic/          # Database migrations
│   └── tests/            # Unit & integration tests
├── frontend/             # Next.js application
│   └── src/
│       ├── app/          # App Router pages + API proxy
│       ├── components/   # React components
│       └── lib/          # API client
├── docs/                 # Logo, documentation
├── scripts/              # Evaluation harness
└── docker-compose.yml    # Full stack orchestration
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 15, React, TypeScript, Tailwind CSS |
| Backend | FastAPI, SQLAlchemy, Alembic, Pydantic |
| Database | PostgreSQL 17 + pgvector |
| Embeddings | Ollama (`nomic-embed-text`) or OpenAI |
| LLM | Ollama (`mistral`) or OpenAI |
| Infrastructure | Docker Compose |

## Testing

```bash
# Backend tests
cd backend && ../.venv/bin/pytest

# Frontend build check
cd frontend && npm run build
```

## Design Principles

- **Retrieval before generation** — answers come from your documents, not hallucination.
- **Honest uncertainty** — "insufficient evidence" is better than a confident wrong answer.
- **Source traceability** — every claim connects back to a specific passage and page.
- **Local-first** — works offline with Ollama; cloud providers are optional.

---

<p align="center">
  Built with FastAPI, Next.js, pgvector, and Ollama.
</p>
