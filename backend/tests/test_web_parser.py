import httpx

from app.services.ingestion.web_parser import WebParser


def test_web_parser_extracts_readable_content(monkeypatch) -> None:
    html = """
    <html>
      <head><title>Fixture Article</title></head>
      <body>
        <article>
          <h1>Grounded Retrieval</h1>
          <p>Retrieval quality matters more than prompt wording.</p>
        </article>
      </body>
    </html>
    """

    def fake_get(*_args, **_kwargs):
        return httpx.Response(
            200,
            text=html,
            request=httpx.Request("GET", "https://example.com/article"),
            headers={"content-type": "text/html"},
        )

    monkeypatch.setattr(httpx, "get", fake_get)

    parsed = WebParser().parse("https://example.com/article")

    assert parsed.title == "Fixture Article"
    assert "retrieval quality matters more than prompt wording" in parsed.cleaned_text.lower()
    assert parsed.source_metadata["ssl_verified"] is True
