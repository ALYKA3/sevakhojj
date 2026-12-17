import json

import pytest

from backend import config, search


def test_scheme_cache_identity_includes_endpoint_model_and_exact_text(monkeypatch, tmp_path):
    cache_path = tmp_path / "embeddings.json"
    monkeypatch.setattr(config, "CACHE", cache_path)
    monkeypatch.setattr(config, "URL", "https://first.example/embeddings")
    monkeypatch.setattr(config, "MODEL", "param2-embedding-v1")
    embedded = []

    def fake_embed(text, *, is_query):
        assert not is_query
        embedded.append(text)
        return [float(len(embedded))]

    monkeypatch.setattr(search.param2, "embed", fake_embed)
    scheme = {"id": "test", "title": "Title", "description": "Description"}
    search.scheme_vectors([scheme])
    search.scheme_vectors([scheme])
    assert len(embedded) == 1

    monkeypatch.setattr(config, "URL", "https://second.example/embeddings")
    search.scheme_vectors([scheme])
    monkeypatch.setattr(config, "URL", "https://second.example/embeddings")
    monkeypatch.setattr(config, "MODEL", "param2-embedding-v2")
    search.scheme_vectors([scheme])
    search.scheme_vectors([{**scheme, "description": "Changed description"}])

    assert len(embedded) == 4
    cache = json.loads(cache_path.read_text(encoding="utf-8"))
    assert len(cache) == 4


def test_search_rejects_inconsistent_embedding_dimensions(monkeypatch):
    monkeypatch.setattr(search, "load_schemes", lambda: [{"id": "test"}])
    monkeypatch.setattr(search, "scheme_vectors", lambda schemes: [[1.0, 0.0]])
    monkeypatch.setattr(search.param2, "embed", lambda query, *, is_query: [1.0])

    with pytest.raises(search.param2.EmbeddingError, match="inconsistent embedding dimensions"):
        search.search("query")
