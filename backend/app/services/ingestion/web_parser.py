from bs4 import BeautifulSoup
import httpx
from readability import Document

from app.services.ingestion.base import BaseSourceParser
from app.services.ingestion.models import NormalizedDocument, NormalizedSection
from app.utils.text import normalize_whitespace


class WebParser(BaseSourceParser):
    def parse(self, location: str) -> NormalizedDocument:
        warnings: list[str] = []
        verify_ssl = True
        try:
            response = httpx.get(location, timeout=30.0, follow_redirects=True)
        except httpx.ConnectError as exc:
            if "certificate verify failed" not in str(exc).lower():
                raise
            warnings.append("SSL verification failed for this page; retried without certificate verification.")
            verify_ssl = False
            response = httpx.get(location, timeout=30.0, follow_redirects=True, verify=False)
        response.raise_for_status()

        readability_doc = Document(response.text)
        article_html = readability_doc.summary(html_partial=True)
        title = readability_doc.short_title() or location

        soup = BeautifulSoup(article_html, "html.parser")
        text = normalize_whitespace(soup.get_text("\n"))

        sections: list[NormalizedSection] = []
        headings = [heading.get_text(" ", strip=True) for heading in soup.find_all(["h1", "h2", "h3"])]
        if headings:
            sections.append(
                NormalizedSection(
                    heading_path=headings[:3],
                    section_label=headings[0],
                    text=text,
                )
            )
        else:
            sections.append(NormalizedSection(text=text))

        return NormalizedDocument(
            title=title,
            canonical_location=str(response.url),
            source_metadata={
                "fetched_url": str(response.url),
                "content_type": response.headers.get("content-type", ""),
                "ssl_verified": verify_ssl,
            },
            raw_text=response.text,
            cleaned_text=text,
            parser_name="web_parser",
            extraction_quality=1.0 if text else 0.0,
            warnings=warnings,
            storage_path=None,
            sections=sections,
        )

