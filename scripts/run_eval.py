from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

import sys


ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.schemas.research import RetrievalResult  # noqa: E402
from app.services.answering import AnsweringService  # noqa: E402


def main() -> None:
    eval_path = ROOT / "tests" / "eval_cases.json"
    cases = json.loads(eval_path.read_text(encoding="utf-8"))
    service = AnsweringService()

    passed = 0
    for case in cases:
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
        answer = service.generate(case["question"], retrievals)
        text = answer.answer_text.lower()
        has_keywords = all(keyword.lower() in text for keyword in case["expected_keywords"])
        matches_insufficient = answer.insufficient_evidence == case["expect_insufficient_evidence"]
        success = has_keywords and matches_insufficient
        passed += int(success)
        print(f"[{'PASS' if success else 'FAIL'}] {case['name']}")

    print(f"\nPassed {passed}/{len(cases)} eval cases.")


if __name__ == "__main__":
    main()

