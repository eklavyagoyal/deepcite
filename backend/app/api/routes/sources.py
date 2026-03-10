from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.db.session import SessionLocal, get_db_session
from app.schemas.source import IngestMarkdownRequest, IngestionResponse, IngestWebRequest, JobResponse, SourceDetail, SourceSummary
from app.services.source_service import SourceService


router = APIRouter()
source_service = SourceService()


def _process_source_job(job_id: UUID) -> None:
    db = SessionLocal()
    try:
        source_service.process_source(db, job_id)
    finally:
        db.close()


@router.get("", response_model=list[SourceSummary])
def list_sources(db: Session = Depends(get_db_session)) -> list[SourceSummary]:
    return source_service.list_sources(db)


@router.get("/{source_id}", response_model=SourceDetail)
def get_source(source_id: UUID, db: Session = Depends(get_db_session)) -> SourceDetail:
    try:
        return source_service.get_source(db, source_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: UUID, db: Session = Depends(get_db_session)) -> JobResponse:
    try:
        return source_service.get_job(db, job_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/pdf", response_model=IngestionResponse)
def ingest_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db_session),
) -> IngestionResponse:
    source, job = source_service.create_pdf_source(db, file)
    background_tasks.add_task(_process_source_job, job.id)
    return IngestionResponse(source_id=source.id, job_id=job.id, status=job.status.value)


@router.post("/web", response_model=IngestionResponse)
def ingest_web(
    request: IngestWebRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db_session),
) -> IngestionResponse:
    source, job = source_service.create_web_source(db, str(request.url), request.title_override)
    background_tasks.add_task(_process_source_job, job.id)
    return IngestionResponse(source_id=source.id, job_id=job.id, status=job.status.value)


@router.post("/markdown", response_model=IngestionResponse)
def ingest_markdown(
    request: IngestMarkdownRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db_session),
) -> IngestionResponse:
    target = Path(request.path).expanduser()
    if not target.exists():
        raise HTTPException(status_code=400, detail="Markdown path does not exist.")
    source, job = source_service.create_markdown_source(db, str(target.resolve()))
    background_tasks.add_task(_process_source_job, job.id)
    return IngestionResponse(source_id=source.id, job_id=job.id, status=job.status.value)


@router.post("/markdown/file", response_model=IngestionResponse)
def ingest_markdown_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db_session),
) -> IngestionResponse:
    if not (file.filename or "").lower().endswith(".md"):
        raise HTTPException(status_code=400, detail="Upload a Markdown `.md` file.")
    source, job = source_service.create_markdown_upload_source(db, file)
    background_tasks.add_task(_process_source_job, job.id)
    return IngestionResponse(source_id=source.id, job_id=job.id, status=job.status.value)


@router.delete("/{source_id}", status_code=204)
def delete_source(source_id: UUID, db: Session = Depends(get_db_session)) -> None:
    try:
        source_service.delete_source(db, source_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{source_id}/reingest", response_model=IngestionResponse)
def reingest_source(
    source_id: UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db_session),
) -> IngestionResponse:
    try:
        job = source_service.create_reingest_job(db, source_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    background_tasks.add_task(_process_source_job, job.id)
    return IngestionResponse(source_id=job.source_id, job_id=job.id, status=job.status.value)

