import json
from typing import Any
from uuid import UUID

import httpx
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.schemas.research import AnswerClaim, RetrievalResult


class StructuredAnswer(BaseModel):
    answer_text: str
    support_level: str
    insufficient_evidence: bool = False
    conflict_detected: bool = False
    claims: list[AnswerClaim] = Field(default_factory=list)
    usage_json: dict[str, Any] = Field(default_factory=dict)


class AnsweringService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def generate(self, question: str, retrievals: list[RetrievalResult]) -> StructuredAnswer:
        if not retrievals:
            return StructuredAnswer(
                answer_text="Insufficient evidence in the current library to answer this question.",
                support_level="insufficient",
                insufficient_evidence=True,
                claims=[],
            )

        if self.settings.llm_api_key:
            try:
                return self._generate_via_api(question, retrievals)
            except Exception:  # noqa: BLE001
                return self._fallback_answer(question, retrievals)

        return self._fallback_answer(question, retrievals)

    def _generate_via_api(self, question: str, retrievals: list[RetrievalResult]) -> StructuredAnswer:
        evidence = [
            {
                "chunk_id": str(item.chunk_id),
                "source_title": item.title,
                "source_type": item.source_type,
                "page_number": item.page_number,
                "heading_path": item.heading_path,
                "content": item.content,
            }
            for item in retrievals
        ]
        system_prompt = (
            "You are a grounded research assistant. Answer only from the provided evidence. "
            "If the evidence is weak or incomplete, say so. Return strict JSON with keys: "
            "answer_text, support_level, insufficient_evidence, conflict_detected, claims. "
            "Each claim must include claim_text and citation_chunk_ids."
        )
        payload = {
            "model": self.settings.llm_model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": json.dumps({"question": question, "evidence": evidence}),
                },
            ],
        }
        headers = {
            "Authorization": f"Bearer {self.settings.llm_api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=60.0) as client:
            response = client.post(f"{self.settings.llm_api_base}/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
            body = response.json()
        content = body["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        claims = [
            AnswerClaim(
                claim_text=item["claim_text"],
                citation_chunk_ids=[UUID(chunk_id) for chunk_id in item.get("citation_chunk_ids", [])],
            )
            for item in parsed.get("claims", [])
        ]
        return StructuredAnswer(
            answer_text=parsed.get("answer_text", ""),
            support_level=parsed.get("support_level", "partial"),
            insufficient_evidence=parsed.get("insufficient_evidence", False),
            conflict_detected=parsed.get("conflict_detected", False),
            claims=claims,
            usage_json=body.get("usage", {}),
        )

    def _fallback_answer(self, question: str, retrievals: list[RetrievalResult]) -> StructuredAnswer:
        top = retrievals[: min(3, len(retrievals))]
        claims: list[AnswerClaim] = []
        lines: list[str] = []
        for item in top:
            claim_text = item.snippet
            claims.append(AnswerClaim(claim_text=claim_text, citation_chunk_ids=[item.chunk_id]))
            heading_suffix = f" ({' / '.join(item.heading_path)})" if item.heading_path else ""
            lines.append(f"- {claim_text}{heading_suffix}")

        answer_text = (
            f"Question: {question}\n\n"
            "Grounded answer assembled from the strongest retrieved evidence:\n"
            + "\n".join(lines)
        )
        return StructuredAnswer(
            answer_text=answer_text,
            support_level="partial" if len(retrievals) < 3 else "strong",
            insufficient_evidence=False,
            conflict_detected=False,
            claims=claims,
            usage_json={"mode": "fallback"},
        )

