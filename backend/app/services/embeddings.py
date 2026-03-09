import hashlib
import math
from typing import Iterable

import httpx

from app.core.config import get_settings


class EmbeddingService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def embed_texts(self, texts: Iterable[str]) -> list[list[float]]:
        text_list = list(texts)
        if not text_list:
            return []
        if self.settings.embedding_api_key:
            return self._embed_via_api(text_list)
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

