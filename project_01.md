# Project 01: Research Copilot With Grounded Citations

## 1. Product Brief

### Product goal

Build a production-quality research assistant that ingests PDFs, web pages, and Markdown notes, then answers questions using only retrieved evidence and returns inspectable citations for every supported claim.

### Primary user

A single power user doing serious reading, note-taking, and synthesis across mixed sources.

### Core user stories

1. I can ingest a PDF, web URL, or Markdown file/folder into a unified research library.
2. I can browse and manage ingested sources and see whether processing succeeded.
3. I can ask questions across my whole library or filtered subsets.
4. I receive answers with citations tied to exact evidence snippets.
5. I can inspect why the system answered the way it did.
6. I can see when the evidence is incomplete, weak, or conflicting.

### Non-negotiable product behaviors

- The system must prefer `insufficient evidence` over unsupported synthesis.
- Every answer claim shown to the user must be tied to one or more source-backed citations.
- Citations must resolve to human-readable source context:
  - PDF page
  - webpage title and URL
  - Markdown file path and heading path
- Source ingestion must preserve enough metadata for later debugging.
- Retrieval and generation must be observable enough to inspect failures.

### Non-goals for v1

- No autonomous browsing or research agents.
- No collaborative multi-user workspaces.
- No model fine-tuning.
- No OCR-first workflow for scanned PDFs.
- No browser extension.
- No billing/auth productization beyond schema seams.

### Success metrics

- Citation correctness: cited snippets actually support the corresponding claim.
- Groundedness: final answers do not add unsupported assertions.
- Retrieval relevance: top retrieved chunks contain answer-bearing evidence.
- Latency: normal query round-trip feels interactive.
- Ingestion reliability: common PDFs, clean webpages, and Markdown notes succeed consistently.

### Top failure modes to actively design against

- Hallucinated or invalid citations.
- Retrieval missing the decisive section.
- Web extraction polluted by navigation/chrome text.
- Chunk boundaries breaking evidence continuity.
- Conflicting sources synthesized without proper warning.
- Duplicate sources overweighting one answer.

---

## 2. Chosen Stack

- Frontend: `Next.js` with App Router and TypeScript
- Backend: `FastAPI`
- Database: `Postgres` with `pgvector`
- ORM and migrations: `SQLAlchemy` + `Alembic`
- Validation: `Pydantic`
- PDF parsing: `PyMuPDF`
- Web content extraction: `httpx` + `BeautifulSoup` + readability-style extraction
- Markdown parsing: `markdown-it-py` or structured heading parsing
- Embeddings: provider-backed embeddings behind a swappable interface
- LLM answering: direct provider SDK/API behind a service interface
- Testing: `pytest` for backend, `vitest`/`playwright`-ready seams for frontend
- Packaging: Docker for backend/frontend/db

### Why this stack

- It fits your Python-heavy strengths and still produces a complete product.
- `Postgres + pgvector` keeps storage, metadata, and vector retrieval in one place.
- Direct LLM service interfaces avoid framework lock-in early.
- The system is production-oriented without being overengineered.

---

## 3. Architecture

```mermaid
flowchart TD
  user[User] --> ui[NextUi]
  ui --> api[FastApi]
  api --> ingest[IngestionService]
  ingest --> parser[SourceParsers]
  parser --> normalizer[NormalizerChunker]
  normalizer --> embed[EmbeddingService]
  embed --> db[(PostgresPgvector)]
  api --> retrieve[RetrievalService]
  retrieve --> db
  retrieve --> assemble[ContextAssembler]
  assemble --> answer[GroundedAnswerService]
  answer --> citations[CitationMapper]
  citations --> ui
  api --> evals[EvalAndObservability]
```

### High-level flow

1. Source is submitted to backend.
2. Backend detects source type and runs the matching parser.
3. Parsed content is normalized into a common document model.
4. Content is sectioned and chunked with metadata.
5. Chunks are embedded and stored in `Postgres + pgvector`.
6. A user question is embedded and used to retrieve relevant chunks.
7. Retrieved chunks are assembled into grounded context.
8. The answer model generates structured output constrained to cited evidence.
9. Citations are mapped back to source metadata and snippets for UI display.

---

## 4. Implementation Milestones

### Milestone 1: Product Skeleton

- Lock scope and product behaviors
- Create project structure
- Write root docs and runbook
- Scaffold backend and frontend
- Prepare database and migrations

### Milestone 2: Ingestion Foundation

- Build unified ingestion pipeline contract
- Implement PDF ingestion
- Implement webpage ingestion
- Implement Markdown ingestion
- Store normalized source data and chunks

### Milestone 3: Retrieval And Grounded Answering

- Add embeddings
- Add vector retrieval
- Add context assembly
- Add structured grounded answer generation
- Add citation mapping and validation

### Milestone 4: Product UI

- Source upload/input flows
- Source library
- Ask/search interface
- Answer panel with citations
- Evidence inspection UX

### Milestone 5: Reliability And Shipping

- Eval harness
- Tests
- Logging and observability
- Docker and local orchestration
- README and demo-ready polish

---

## 5. Detailed Step-By-Step Execution Plan

## Step 1: Scope Lock

### Goal

Freeze what the product must and must not do.

### Todo list

- Write the one-sentence product definition.
- Define core user stories.
- Define v1 non-goals.
- Define measurable success metrics.
- Define failure modes and trust requirements.
- Decide what counts as a grounded answer.
- Decide when the system must refuse to answer.

### Done criteria

- Anyone reading this file can tell exactly what v1 is.

## Step 2: Repository Skeleton

### Goal

Create a clean structure for fast backend/frontend iteration.

### Todo list

- Create `backend/`, `frontend/`, `docs/`, `scripts/`, `tests/`.
- Add root `README.md`.
- Add root `.env.example`.
- Add local development runbook.
- Decide package management approach.
- Add lint/format/test commands.

### Done criteria

- A new contributor can run the project locally from documentation.

## Step 3: Backend Foundation

### Goal

Stand up a maintainable `FastAPI` service with app config, routing, and service seams.

### Todo list

- Create backend app package structure.
- Add settings/config system.
- Add API router structure.
- Add health check endpoint.
- Add dependency wiring for database and service interfaces.
- Add error response conventions.
- Add logging configuration.

### Done criteria

- Backend starts cleanly and exposes a working API skeleton.

## Step 4: Frontend Foundation

### Goal

Stand up a clean `Next.js` app for a real product UI.

### Todo list

- Bootstrap App Router frontend.
- Add app shell layout.
- Add shared design tokens/styles.
- Add API client layer.
- Add route structure for sources and research chat.
- Add loading/error UI primitives.

### Done criteria

- Frontend runs and can call backend health endpoints.

## Step 5: Storage And Schema Design

### Goal

Lock the persistent data model before business logic grows.

### Todo list

- Create tables for:
  - `sources`
  - `documents`
  - `document_versions`
  - `chunks`
  - `queries`
  - `answers`
  - `answer_citations`
  - `ingestion_jobs`
- Decide unique constraints and dedupe rules.
- Add content hashes and versioning fields.
- Add vector column for chunk embeddings.
- Preserve source span metadata for citations.
- Add migration files.

### Done criteria

- Schema supports ingestion, retrieval, answer storage, and traceability.

## Step 6: Ingestion Pipeline Contract

### Goal

Make all source types pass through one normalized pipeline.

### Todo list

- Define normalized document models.
- Define parser interface.
- Define ingestion job lifecycle.
- Define normalization rules.
- Define section model.
- Define chunk metadata contract.
- Add structured ingestion logs.

### Done criteria

- PDF/web/Markdown all feed the same chunk persistence path.

## Step 7: PDF Ingestion

### Goal

Support reliable text extraction from normal PDFs with page-aware citations.

### Todo list

- Add PDF upload endpoint.
- Store uploaded PDF in local data directory.
- Extract text page by page.
- Preserve page numbers and page spans.
- Normalize repeated whitespace.
- Detect weak extraction quality.
- Store parsing warnings.
- Add fixture-based tests.

### Done criteria

- PDF chunks can be cited back to exact page references.

## Step 8: Web Ingestion

### Goal

Turn URLs into clean article-like research documents.

### Todo list

- Add URL ingestion endpoint.
- Fetch HTML safely.
- Extract readable main content.
- Capture title, canonical URL, and metadata.
- Remove obvious chrome noise.
- Snapshot cleaned content for reproducibility.
- Add tests for multiple page types.

### Done criteria

- Clean webpages appear in the source library and answering pipeline.

## Step 9: Markdown Ingestion

### Goal

Treat notes as structured first-class sources.

### Todo list

- Add file/folder Markdown ingestion endpoint.
- Parse headings into section hierarchy.
- Parse frontmatter if present.
- Preserve file path metadata.
- Re-ingest changed files by checksum.
- Add tests for long and structured notes.

### Done criteria

- Markdown notes are searchable and citable by file path and heading.

## Step 10: Chunking And Normalization

### Goal

Produce high-quality retrieval units without losing source semantics.

### Todo list

- Implement semantic-first chunking.
- Add token-size fallback splitting.
- Preserve heading path, page number, paragraph index, and offsets.
- Add overlap rules.
- Remove near-duplicate chunks.
- Tune chunk size defaults.
- Add chunking tests.

### Done criteria

- Retrieved chunks are coherent enough for grounded answers.

## Step 11: Embedding Service

### Goal

Index chunks and queries through a swappable embedding layer.

### Todo list

- Define embedding service interface.
- Implement default provider-backed embeddings.
- Add batching.
- Add caching by content hash.
- Store embedding model/version metadata.
- Add embed smoke tests.

### Done criteria

- Chunks and queries can be embedded and searched consistently.

## Step 12: Retrieval Service

### Goal

Fetch relevant evidence before any answer generation.

### Todo list

- Implement vector similarity retrieval.
- Support metadata filters.
- Add configurable top-k.
- Add neighboring chunk expansion.
- Add retrieval debugging logs.
- Add retrieval inspection endpoint.

### Done criteria

- Backend can return ranked evidence sets for a query.

## Step 13: Grounded Answer Generation

### Goal

Generate structured answers that only use retrieved evidence.

### Todo list

- Define answer prompt contract.
- Require citation ids for each claim.
- Add `insufficient_evidence` mode.
- Add `conflict_detected` mode.
- Create structured answer schema.
- Validate output against retrieved chunk ids.
- Prevent unsupported claims from reaching final response.

### Done criteria

- Answers are backed by verifiable chunk references.

## Step 14: Citation Mapping

### Goal

Translate internal chunk references into inspectable user-facing citations.

### Todo list

- Map chunk ids to source metadata.
- Build snippet extraction for evidence windows.
- Support PDF page references.
- Support webpage title and URL.
- Support Markdown file path and heading path.
- Validate citation integrity.

### Done criteria

- UI can render readable citations with confidence.

## Step 15: Backend API Completion

### Goal

Expose all required ingestion, retrieval, and answering capabilities cleanly.

### Todo list

- Add source ingestion endpoints.
- Add source listing/detail endpoints.
- Add query/answer endpoint.
- Add citation lookup endpoint.
- Add reingest/delete endpoints.
- Add job status endpoint.
- Add OpenAPI-ready schemas.

### Done criteria

- Backend API supports all v1 product flows.

## Step 16: UI For Source Management

### Goal

Let the user ingest and manage a research library comfortably.

### Todo list

- Build dashboard/home screen.
- Build PDF upload form.
- Build URL ingestion form.
- Build Markdown path/folder ingestion form.
- Build source list with filters.
- Build source detail page.
- Show ingestion warnings and status.

### Done criteria

- User can populate and manage the research library from the UI.

## Step 17: UI For Research Q&A

### Goal

Make asking questions and inspecting evidence feel trustworthy.

### Todo list

- Build ask interface.
- Add filter controls for scoped search.
- Render structured answer text.
- Render support status badges.
- Render per-claim citations.
- Render expandable evidence snippets.
- Show insufficient evidence and conflict states clearly.

### Done criteria

- User can ask questions and inspect supporting evidence without leaving the app.

## Step 18: Observability

### Goal

Make failures inspectable so the product can improve.

### Todo list

- Add ingestion logs.
- Add retrieval logs.
- Add answer generation logs.
- Track latency.
- Track token usage and estimated cost.
- Add developer debug endpoints/views.

### Done criteria

- We can debug wrong answers systematically instead of guessing.

## Step 19: Evaluation Harness

### Goal

Measure retrieval and grounding quality on representative cases.

### Todo list

- Create seed evaluation dataset.
- Add factual lookup cases.
- Add synthesis cases.
- Add insufficient-evidence cases.
- Add conflict cases.
- Add noisy-source cases.
- Add scripts to run evals and record results.

### Done criteria

- Prompt or retrieval changes can be checked against a fixed eval set.

## Step 20: Tests And Hardening

### Goal

Ship a stable product, not a fragile demo.

### Todo list

- Add parser unit tests.
- Add chunking unit tests.
- Add citation mapping tests.
- Add API integration tests.
- Add frontend rendering tests.
- Add end-to-end smoke seams.
- Improve errors and empty states.
- Tune performance bottlenecks.

### Done criteria

- Core flows work consistently and are defendable in a portfolio/demo setting.

## Step 21: Deployment And Demo Readiness

### Goal

Make the project runnable, shareable, and portfolio-ready.

### Todo list

- Add Dockerfiles.
- Add local compose/dev orchestration.
- Add environment docs.
- Add sample source fixtures.
- Add screenshots/demo checklist.
- Write polished root README.

### Done criteria

- Another engineer can clone, run, and understand the product.

---

## 6. API Surface Plan

### Ingestion

- `POST /api/v1/sources/pdf`
- `POST /api/v1/sources/web`
- `POST /api/v1/sources/markdown`
- `GET /api/v1/sources`
- `GET /api/v1/sources/{source_id}`
- `DELETE /api/v1/sources/{source_id}`
- `POST /api/v1/sources/{source_id}/reingest`

### Jobs

- `GET /api/v1/jobs/{job_id}`

### Querying

- `POST /api/v1/research/query`
- `POST /api/v1/research/retrieve`
- `GET /api/v1/citations/{citation_id}`

### System

- `GET /health`
- `GET /api/v1/debug/retrieval`
- `GET /api/v1/debug/config`

---

## 7. Schema Plan

### `sources`

- stable source identity
- source type
- canonical location
- display title
- source metadata
- lifecycle status

### `documents`

- normalized logical document linked to source
- latest document metadata

### `document_versions`

- immutable content snapshots
- checksum
- extracted text
- parse metadata
- version timestamps

### `chunks`

- version link
- chunk index
- text
- display snippet
- heading/page/section metadata
- start and end offsets
- embedding vector

### `queries`

- user question
- filters
- retrieval metadata
- latency

### `answers`

- query link
- structured answer
- support level
- conflict flag
- usage metadata

### `answer_citations`

- answer link
- chunk link
- claim reference
- display ordering

### `ingestion_jobs`

- job status
- progress
- warnings
- error payload

---

## 8. Trust And Quality Rules

- Never display a citation that cannot be resolved to a real chunk.
- Never display a supported claim without at least one citation.
- When evidence is missing, say so plainly.
- When sources disagree, surface the disagreement.
- Keep source provenance visible in the UI.
- Preserve offsets/page references from the start.
- Log enough retrieval context to debug failures.

---

## 9. Immediate Build Order

1. Scope lock and operating document
2. Monorepo skeleton
3. Backend foundation
4. Frontend foundation
5. Storage and migrations
6. Ingestion pipeline
7. Source parsers
8. Chunking and embeddings
9. Retrieval
10. Grounded answering
11. Citation UX contract
12. Product UI
13. Observability
14. Evaluation and tests
15. Docker and polish

---

## 10. Milestone Tracker

- [x] Scope and operating document
- [x] Monorepo skeleton
- [x] Backend foundation
- [x] Frontend foundation
- [x] Storage and migrations
- [x] Ingestion pipeline
- [x] PDF ingestion
- [x] Web ingestion
- [x] Markdown ingestion
- [x] Chunking and embeddings
- [x] Retrieval
- [x] Grounded answering
- [x] Citation mapping
- [x] Product API
- [x] Product UI
- [x] Observability
- [x] Evaluation harness
- [x] Tests and hardening
- [x] Docker and demo readiness

