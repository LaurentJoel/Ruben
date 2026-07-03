"""Tests du service d'ingestion RAG (logique pure, sans DB ni cloud)."""

from __future__ import annotations

import json

import pytest

from app.services import dataset_ingestion


class FakeEmbedder:
    def __init__(self, fail: bool = False):
        self.fail = fail
        self.calls = 0

    async def embed(self, text: str) -> list[float]:
        self.calls += 1
        if self.fail:
            raise RuntimeError("embedding indisponible")
        return [0.1, 0.2, 0.3]


class FakeDatasetRepo:
    def __init__(self):
        self.staged: list[dict] = []
        self.statuts: list[tuple[str, dict | None]] = []

    async def add_staging_rows(self, dataset_id: str, rows: list[dict]) -> None:
        self.staged.extend(rows)

    async def set_statut(self, dataset_id: str, statut: str, rapport: dict | None = None) -> None:
        self.statuts.append((statut, rapport))


def _jsonl(*objs: dict) -> bytes:
    return ("\n".join(json.dumps(o) for o in objs)).encode("utf-8")


async def test_ingest_valid_rows_all_staged():
    repo, emb = FakeDatasetRepo(), FakeEmbedder()
    raw = _jsonl(
        {"contenu": "Fièvre et toux", "metadata": {"specialite": "pneumologie"}},
        {"contenu": "Douleur au ventre", "metadata": {"severite": "modere"}},
    )
    rapport = await dataset_ingestion.ingest("d1", raw, repo, emb)

    assert len(repo.staged) == 2
    assert repo.staged[0]["embedding"] == [0.1, 0.2, 0.3]
    assert rapport == {"total": 2, "valides": 2, "rejetes": 0, "erreurs": []}
    assert repo.statuts[-1][0] == "en_attente_validation"


async def test_ingest_mixed_valid_and_invalid_rows():
    repo, emb = FakeDatasetRepo(), FakeEmbedder()
    raw = (
        _jsonl({"contenu": "Ligne valide", "metadata": {}})
        + b"\n"
        + b'{"contenu": ""}\n'          # contenu vide
        + b"pas du json\n"              # JSON invalide
        + b'{"contenu": "ok", "metadata": []}\n'  # metadata non-objet
    )
    rapport = await dataset_ingestion.ingest("d2", raw, repo, emb)

    assert rapport["valides"] == 1
    assert rapport["rejetes"] == 3
    assert len(repo.staged) == 1
    assert len(rapport["erreurs"]) == 3
    assert repo.statuts[-1][0] == "en_attente_validation"


async def test_ingest_empty_file_is_parse_error():
    repo, emb = FakeDatasetRepo(), FakeEmbedder()
    rapport = await dataset_ingestion.ingest("d3", b"   \n  \n", repo, emb)

    assert repo.staged == []
    assert repo.statuts[-1][0] == "erreur_parsing"
    assert rapport["valides"] == 0


async def test_ingest_embedder_failure_is_embedding_error():
    repo, emb = FakeDatasetRepo(), FakeEmbedder(fail=True)
    raw = _jsonl({"contenu": "Fièvre", "metadata": {}})
    rapport = await dataset_ingestion.ingest("d4", raw, repo, emb)

    assert repo.staged == []
    assert repo.statuts[-1][0] == "erreur_embedding"
    assert "vectorisation" in rapport["message"]


def test_parse_jsonl_skips_blank_lines():
    valides, rejets = dataset_ingestion.parse_jsonl(
        b'\n{"contenu": "x", "metadata": {}}\n\n')
    assert len(valides) == 1
    assert rejets == []
