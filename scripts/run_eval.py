from __future__ import annotations

import json
from pathlib import Path
from uuid import UUID, uuid4

import sys


ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.schemas.research import RetrievalResult  # noqa: E402
from app.services.answering import AnsweringService  # noqa: E402


def _citation_pages(answer, page_lookup: dict[UUID, int | None]) -> set[int]:
    pages: set[int] = set()
    for claim in answer.claims:
        for chunk_id in claim.citation_chunk_ids:
            page_number = page_lookup.get(chunk_id)
            if page_number is not None:
                pages.add(page_number)
    return pages


def main() -> None:
    eval_path = ROOT / "tests" / "eval_cases.json"
    cases = json.loads(eval_path.read_text(encoding="utf-8"))
    service = AnsweringService()

    passed = 0
    total_keyword_hits = 0
    total_keywords = 0
    citation_page_hits = 0
    citation_page_checks = 0
    for case in cases:
        page_lookup: dict[UUID, int | None] = {}
        retrievals = [
            RetrievalResult(
                chunk_id=uuid4(),
                source_id=uuid4(),
                source_type=item["source_type"],
                title=item["title"],
                score=0.1,
                content=item["content"],
                snippet=item["snippet"],
                heading_path=item.get("heading_path", []),
                page_number=item.get("page_number"),
            )
            for item in case["retrievals"]
        ]
        for retrieval in retrievals:
            page_lookup[retrieval.chunk_id] = retrieval.page_number

        answer = service.generate(case["question"], retrievals)
        text = answer.answer_text.lower()
        support_level = answer.support_level.value if hasattr(answer.support_level, "value") else answer.support_level
        keyword_hits = sum(keyword.lower() in text for keyword in case["expected_keywords"])
        expected_keyword_count = len(case["expected_keywords"])
        total_keyword_hits += keyword_hits
        total_keywords += expected_keyword_count
        has_keywords = keyword_hits == expected_keyword_count
        matches_insufficient = answer.insufficient_evidence == case["expect_insufficient_evidence"]
        matches_support = support_level == case.get("expected_support_level", support_level)

        expected_pages = set(case.get("expected_citation_pages", []))
        actual_pages = _citation_pages(answer, page_lookup)
        matches_pages = not expected_pages or expected_pages.issubset(actual_pages)
        if expected_pages:
            citation_page_checks += len(expected_pages)
            citation_page_hits += len(expected_pages.intersection(actual_pages))

        success = has_keywords and matches_insufficient and matches_support and matches_pages
        passed += int(success)
        print(
            f"[{'PASS' if success else 'FAIL'}] {case['name']} | "
            f"keywords {keyword_hits}/{expected_keyword_count} | "
            f"support={support_level} | "
            f"pages={sorted(actual_pages) if actual_pages else []}"
        )

        if not success and retrievals:
            print("  retrieval debug:")
            for retrieval in retrievals:
                print(
                    f"   - page={retrieval.page_number} score={retrieval.score:.2f} "
                    f"snippet={retrieval.snippet}"
                )

    print(f"\nPassed {passed}/{len(cases)} eval cases.")
    if total_keywords:
        print(f"Answer keyword coverage: {total_keyword_hits}/{total_keywords}")
    if citation_page_checks:
        print(f"Citation page correctness: {citation_page_hits}/{citation_page_checks}")
    print("Parse sanity: covered by backend PDF parser/chunking pytest suite.")
    print("Retrieval hit rate: covered by backend PDF retrieval pytest suite.")


if __name__ == "__main__":
    main()

