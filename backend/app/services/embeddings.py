import hashlib
import logging
import math
from typing import Iterable

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def embed_texts(self, texts: Iterable[str]) -> list[list[float]]:
        text_list = list(texts)
        if not text_list:
            return []
        if self.settings.embedding_api_key:
            try:
                return self._embed_via_api(text_list)
            except Exception as exc:
                logger.error(
                    "Embedding API call to %s failed: %s — falling back to deterministic embeddings",
                    self.settings.embedding_api_base,
                    exc,
                )
                return [self._deterministic_embedding(text) for text in text_list]
        logger.warning("No EMBEDDING_API_KEY set — using deterministic hash embeddings")
        return [self._deterministic_embedding(text) for text in text_list]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]

    def _embed_via_api(self, texts: list[str]) -> list[list[float]]:
        headers = {
            "Authorization": f"Bearer {self.settings.embedding_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.settings.embedding_model,
            "input": texts,
        }
        with httpx.Client(timeout=60.0) as client:
            response = client.post(f"{self.settings.embedding_api_base}/embeddings", json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()["data"]
        return [item["embedding"] for item in data]

    def _deterministic_embedding(self, text: str) -> list[float]:
        dimension = self.settings.embedding_dimension
        buckets = [0.0] * dimension
        for token in text.lower().split():
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            bucket = int.from_bytes(digest[:4], "big") % dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            buckets[bucket] += sign

        norm = math.sqrt(sum(value * value for value in buckets)) or 1.0
        return [value / norm for value in buckets]
