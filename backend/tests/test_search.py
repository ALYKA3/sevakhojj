import hashlib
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
    monkeypatch.setattr(search, "load_schemes", lambda: [{"id": "test", "state": "All India", "category": "Health"}])
    monkeypatch.setattr(search, "scheme_vectors", lambda schemes: [[1.0, 0.0]])
    monkeypatch.setattr(search.param2, "embed", lambda query, *, is_query: [1.0])

    with pytest.raises(search.param2.EmbeddingError, match="inconsistent embedding dimensions"):
        search.search("query")


def test_scheme_embedding_text_includes_searchable_details(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "CACHE", tmp_path / "cache.json")
    monkeypatch.setattr(config, "URL", "https://example.test/embeddings")
    monkeypatch.setattr(config, "MODEL", "param2")
    captured = []
    monkeypatch.setattr(search.param2, "embed", lambda text, *, is_query: captured.append(text) or [1.0])

    search.scheme_vectors([{
        "id": "scheme-1", "title": "Title", "category": "Health", "state": "All India",
        "description": "Overview", "eligibility": "Age 70 or above", "benefits": "Hospital cover",
        "documents": ["Aadhaar"], "application_process": "Apply online",
        "localized": {"hi": {"title": "आधिकारिक हिंदी नाम", "summary": "आधिकारिक हिंदी अंश"}},
        "multilingual_passages": {"bn": {"text": "বাংলা সরকারি তথ্য"}},
    }])

    assert len(captured) == 1
    for field in ("Scheme: Title", "Category: Health", "Coverage: All India", "Overview: Overview",
                  "Eligibility: Age 70 or above", "Benefits: Hospital cover", "Documents: Aadhaar",
                  "Application: Apply online", "Official hi title: आधिकारिक हिंदी नाम",
                  "Official hi excerpt: आधिकारिक हिंदी अंश", "Official bn passage: বাংলা সরকারি তথ্য"):
        assert field in captured[0]


def test_corrupt_scheme_cache_is_rebuilt(monkeypatch, tmp_path):
    cache_path = tmp_path / "embeddings.json"
    cache_path.write_text("not-json", encoding="utf-8")
    monkeypatch.setattr(config, "CACHE", cache_path)
    monkeypatch.setattr(config, "URL", "https://example.test/embeddings")
    monkeypatch.setattr(config, "MODEL", "param2")
    monkeypatch.setattr(search.param2, "embed", lambda text, *, is_query: [1.0, 0.0])

    vectors = search.scheme_vectors([{"id": "scheme", "title": "Verified title"}])

    assert vectors == [[1.0, 0.0]]
    assert isinstance(json.loads(cache_path.read_text(encoding="utf-8")), dict)


def test_invalid_cached_vector_is_recomputed(monkeypatch, tmp_path):
    cache_path = tmp_path / "embeddings.json"
    monkeypatch.setattr(config, "CACHE", cache_path)
    monkeypatch.setattr(config, "URL", "https://example.test/embeddings")
    monkeypatch.setattr(config, "MODEL", "param2")
    scheme = {"id": "scheme", "title": "Verified title"}
    identity_text = "Scheme: Verified title"
    identity = json.dumps({"url": config.URL, "model": config.MODEL,
                           "representation": "scheme-fields-v4", "text": identity_text},
                          ensure_ascii=False, sort_keys=True)
    key = hashlib.sha256(identity.encode("utf-8")).hexdigest()
    cache_path.write_text(json.dumps({key: [float("inf"), 0.0]}), encoding="utf-8")
    monkeypatch.setattr(search.param2, "embed", lambda text, *, is_query: [0.0, 1.0])

    assert search.scheme_vectors([scheme]) == [[0.0, 1.0]]


def test_category_with_no_schemes_skips_embedding_calls(monkeypatch):
    monkeypatch.setattr(search, "load_schemes", lambda: [{"id": "test", "state": "All India", "category": "Health"}])
    monkeypatch.setattr(search.param2, "embed", lambda *args, **kwargs: pytest.fail("should not call model"))

    assert search.search("housing", category="Housing") == []
