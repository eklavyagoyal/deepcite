from app.services.chunking import ChunkingService
from app.services.ingestion.models import NormalizedDocument, NormalizedSection


def test_chunking_splits_large_sections() -> None:
    section = NormalizedSection(
        heading_path=["Long Section"],
        text=("Paragraph one. " * 80) + "\n\n" + ("Paragraph two. " * 80),
    )
    document = NormalizedDocument(
        title="Test",
        canonical_location="/tmp/test",
        raw_text=section.text,
        cleaned_text=section.text,
        parser_name="unit_test",
        sections=[section],
    )

    chunks = ChunkingService(max_chars=300, overlap_chars=50).chunk_document(document)

    assert len(chunks) >= 2
    assert all(chunk.heading_path == ["Long Section"] for chunk in chunks)
    assert all(len(chunk.content) <= 350 for chunk in chunks)

