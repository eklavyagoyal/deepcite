import numpy as np

from app.services.retrieval import RetrievalService
from app.utils.text import tokenize


def test_cosine_similarity_accepts_numpy_embeddings() -> None:
    service = RetrievalService()

    score = service._cosine_similarity([1.0, 0.0, 0.0], np.array([1.0, 0.0, 0.0]))

    assert score == 1.0


def test_tokenize_preserves_german_words() -> None:
    tokens = tokenize("Worum geht es in dieser Einführung zur optischen Bank und Linsen?")

    assert "optischen" in tokens
    assert "bank" in tokens
    assert "linsen" in tokens


def test_summary_query_boosts_intro_pages_and_penalizes_formula_heavy_chunks() -> None:
    service = RetrievalService()

    intro_score = service._hybrid_score(
        vector_score=0.01,
        lexical_score=0.0,
        source_type="pdf",
        page_number=1,
        content="In diesem Versuch untersuchen wir die Brennweite einer Linse und den Aufbau der optischen Bank.",
        chunk_index=0,
        summary_query=True,
    )
    formula_score = service._hybrid_score(
        vector_score=0.01,
        lexical_score=0.0,
        source_type="pdf",
        page_number=8,
        content="f = (7.00 ± 0.28) cm ⇔ f = (70.0 ± 2.8) mm (36)",
        chunk_index=18,
        summary_query=True,
    )

    assert intro_score > formula_score
