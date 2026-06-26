"""Unit tests for RAG utilities."""

import pytest
from app.services.rag import extract_candidates, RagDocument


def make_doc(specialite: str, similarity: float = 0.9) -> RagDocument:
    return RagDocument(
        id="1",
        content="test content",
        metadata={"specialite": specialite, "symptomes": [], "diagnostic": "", "severite": ""},
        similarity=similarity,
    )


def test_extract_candidates_unique():
    docs = [make_doc("cardiologie"), make_doc("cardiologie"), make_doc("neurologie")]
    candidates = extract_candidates(docs)
    assert candidates.count("cardiologie") == 1
    assert "neurologie" in candidates


def test_extract_candidates_order_preserved():
    docs = [make_doc("pneumologie"), make_doc("cardiologie")]
    candidates = extract_candidates(docs)
    assert candidates[0] == "pneumologie"
    assert candidates[1] == "cardiologie"


def test_extract_candidates_empty():
    assert extract_candidates([]) == []


def test_extract_candidates_no_specialite():
    doc = RagDocument("1", "content", {}, 0.8)
    assert extract_candidates([doc]) == []
