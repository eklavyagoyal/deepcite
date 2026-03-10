import json
import re
import unicodedata
from typing import Any
from uuid import UUID

import httpx
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.schemas.research import AnswerClaim, RetrievalResult
from app.utils.text import formula_density, is_summary_query, tokenize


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
            language = self._detect_language(question)
            return StructuredAnswer(
                answer_text=(
                    "Nicht genug belastbare Evidenz in der aktuellen Bibliothek, um diese Frage zu beantworten."
                    if language == "de"
                    else "Insufficient evidence in the current library to answer this question."
                ),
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
        language = self._detect_language(question, retrievals)
        candidate_claims = self._select_candidate_claims(question, retrievals)
        if not candidate_claims:
            return StructuredAnswer(
                answer_text=(
                    "Nicht genug belastbare Evidenz in der aktuellen Bibliothek, um diese Frage zu beantworten."
                    if language == "de"
                    else "Insufficient evidence in the current library to answer this question."
                ),
                support_level="insufficient",
                insufficient_evidence=True,
                conflict_detected=False,
                claims=[],
                usage_json={"mode": "fallback"},
            )

        claims = [
            AnswerClaim(
                claim_text=item["claim_text"],
                citation_chunk_ids=item["citation_chunk_ids"],
            )
            for item in candidate_claims
        ]
        answer_text = " ".join(item["claim_text"] for item in candidate_claims)
        support_level = "strong" if len(candidate_claims) >= 3 else "partial"
        return StructuredAnswer(
            answer_text=answer_text,
            support_level=support_level,
            insufficient_evidence=False,
            conflict_detected=False,
            claims=claims,
            usage_json={"mode": "fallback"},
        )

    def _select_candidate_claims(self, question: str, retrievals: list[RetrievalResult]) -> list[dict[str, Any]]:
        question_tokens = tokenize(question)
        summary_query = is_summary_query(question)
        candidates: list[dict[str, Any]] = []
        seen_signatures: set[str] = set()

        for retrieval in retrievals[: min(8, len(retrievals))]:
            sentences = self._extract_sentences(retrieval.content or retrieval.snippet)
            for sentence in sentences:
                signature = self._normalize_signature(sentence)
                if not signature or signature in seen_signatures:
                    continue
                if len(signature.split()) < 4:
                    continue
                score = self._sentence_score(question_tokens, sentence, retrieval, summary_query)
                if score <= 0:
                    continue
                seen_signatures.add(signature)
                candidates.append(
                    {
                        "claim_text": self._format_sentence(sentence),
                        "citation_chunk_ids": [retrieval.chunk_id],
                        "score": score,
                    }
                )

        candidates.sort(key=lambda item: item["score"], reverse=True)
        return candidates[:3]

    def _extract_sentences(self, text: str) -> list[str]:
        parts = re.split(r"(?<=[.!?])\s+|\n{2,}", text)
        return [part.strip() for part in parts if part.strip()]

    def _sentence_score(
        self,
        question_tokens: list[str],
        sentence: str,
        retrieval: RetrievalResult,
        summary_query: bool,
    ) -> float:
        sentence_tokens = set(tokenize(sentence))
        overlap = len(sentence_tokens.intersection(question_tokens))
        numeric_bonus = 1 if any(char.isdigit() for char in sentence) else 0
        pdf_bonus = 0.25 if retrieval.source_type == "pdf" and retrieval.page_number is not None else 0.0
        length_penalty = 0.15 if len(sentence.split()) < 6 else 0.0
        formula_penalty = formula_density(sentence) * (0.8 if summary_query else 0.25)
        intro_bonus = 0.0
        if summary_query and retrieval.source_type == "pdf" and retrieval.page_number is not None and retrieval.page_number <= 2:
            intro_bonus = 0.35
        return (
            retrieval.score
            + (overlap * 0.5)
            + numeric_bonus
            + pdf_bonus
            + intro_bonus
            + self._summary_sentence_bonus(sentence, summary_query)
            - length_penalty
            - formula_penalty
        )

    def _format_sentence(self, sentence: str) -> str:
        clean = " ".join(sentence.split()).strip()
        if not clean:
            return clean
        if clean[-1] not in ".!?":
            clean += "."
        return clean[0].upper() + clean[1:]

    def _normalize_signature(self, text: str) -> str:
        return " ".join(tokenize(text))

    def _detect_language(self, question: str, retrievals: list[RetrievalResult] | None = None) -> str:
        question_text = unicodedata.normalize("NFKC", question).casefold()
        evidence_text = " ".join(item.content for item in retrievals[:2]) if retrievals else ""
        combined = f"{question_text} {unicodedata.normalize('NFKC', evidence_text).casefold()}"
        german_markers = [" der ", " die ", " das ", " und ", " nicht ", "worum", "über", "ueber", "ä", "ö", "ü", "ß"]
        if any(marker in f" {combined} " for marker in german_markers):
            return "de"
        return "en"

    def _summary_sentence_bonus(self, sentence: str, summary_query: bool) -> float:
        if not summary_query:
            return 0.0
        normalized = unicodedata.normalize("NFKC", sentence).casefold()
        markers = [
            "in diesem versuch",
            "in diesem protokoll",
            "ziel des versuchs",
            "einleitung",
            "zusammenfassung",
            "abstract",
            "introduction",
            "this paper",
            "this report",
            "we investigate",
            "wir untersuchen",
            "wir bestimmen",
        ]
        return 0.45 if any(marker in normalized for marker in markers) else 0.0

