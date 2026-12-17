import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.search import load_schemes
from backend.similarity import cosine

client = TestClient(app)
SUPPORTED_LANGUAGES = {
    "en", "as", "bn", "brx", "doi", "gu", "hi", "kn", "ks", "kok", "mai",
    "ml", "mni", "mr", "ne", "or", "pa", "sa", "sat", "sd", "ta", "te", "ur",
}


def test_cosine():
    assert cosine([1, 0], [1, 0]) == 1
    assert cosine([1, 0], [0, 1]) == 0
    for bad in ([0, 0], [1, 0, 0]):
        with pytest.raises(ValueError):
            cosine([1, 0], bad)


def test_search():
    r = client.post("/api/search", json={"query": "scholarship for student"})
    body = r.json()
    assert r.status_code == 200
    assert body["total_results"] == min(len(load_schemes()), 5)
    assert body["results"][0]["summaries"]["en"]


def test_api_returns_official_localized_scheme_text(monkeypatch):
    scheme = next(s for s in load_schemes() if s["id"] == "pmjay-70plus")
    scheme["score"] = 0.9
    monkeypatch.setattr("backend.main.search.search", lambda *args, **kwargs: [scheme])

    response = client.post("/api/search", json={"query": "70+ health support"})

    assert response.status_code == 200
    localized = response.json()["results"][0]["localized"]["hi"]
    assert localized["title"]
    assert localized["summary"]
    assert localized["source_url"].startswith("https://")


def test_api_returns_multilingual_retrieval_passages(monkeypatch):
    scheme = next(s for s in load_schemes() if s["id"] == "pm-svanidhi")
    scheme["score"] = 0.9
    monkeypatch.setattr("backend.main.search.search", lambda *args, **kwargs: [scheme])

    response = client.post("/api/search", json={"query": "street vendor business support"})

    assert response.status_code == 200
    passages = response.json()["results"][0]["multilingual_passages"]
    assert {"as", "bn", "gu", "hi", "kn", "ml", "mni", "mr", "or", "pa", "ta", "te", "ur"} <= set(passages)
    assert all(item["source_url"].startswith("https://") for item in passages.values())
    assert all(item["source_date"] == "2023-06-28" for item in passages.values())


def test_seed_schemes_are_source_linked():
    schemes = load_schemes()

    assert schemes
    assert all(not scheme["title"].startswith("SAMPLE:") for scheme in schemes)
    assert all(scheme["source_url"].startswith("https://") for scheme in schemes)
    assert all(scheme["last_verified"] for scheme in schemes)
    assert all("en" in scheme["summaries"] for scheme in schemes)
    assert all(set(scheme["summaries"]) == {"en"} for scheme in schemes)


def test_blank_query():
    assert client.post("/api/search", json={"query": "  "}).status_code == 422


def test_frontend_served():
    assert "SevaKhoj" in client.get("/").text
