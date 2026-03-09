from pathlib import Path

from app.services.ingestion.markdown_parser import MarkdownParser


def test_markdown_parser_preserves_heading_path(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.md"
    file_path.write_text(
        "# Intro\n\nThis is an introduction.\n\n## Details\n\nA more detailed note section.",
        encoding="utf-8",
    )

    parsed = MarkdownParser().parse(str(file_path))

    assert parsed.title == "sample"
    assert len(parsed.sections) == 2
    assert parsed.sections[0].heading_path == ["Intro"]
    assert parsed.sections[1].heading_path == ["Intro", "Details"]

