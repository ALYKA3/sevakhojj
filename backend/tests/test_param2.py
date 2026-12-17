import httpx
import pytest

from backend import config, param2


def test_embed_accepts_query_flag_in_mock_mode(monkeypatch):
    monkeypatch.setattr(config, "MODE", "mock")

    assert len(param2.embed("नमस्ते", is_query=True)) == 256


def test_embed_live_uses_configured_request(monkeypatch):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "https://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    captured = {}

    def fake_post(url, *, headers, json, timeout):
        captured.update(url=url, headers=headers, json=json, timeout=timeout)
        request = httpx.Request("POST", url)
        return httpx.Response(
            200,
            json={"data": [{"embedding": [0.012, -0.034]}]},
            request=request,
        )

    monkeypatch.setattr(param2.httpx, "post", fake_post)

    assert param2.embed("नमस्ते", is_query=True) == [0.012, -0.034]
    assert captured["url"] == config.URL
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert captured["json"] == {
        "model": "param2-embedding",
        "input": "नमस्ते",
        "instruction": "Retrieve text based on user query.",
    }
    assert captured["timeout"] == 30.0


def test_embed_live_does_not_instruct_documents(monkeypatch):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "https://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    captured = {}

    def fake_post(url, *, headers, json, timeout):
        captured.update(json=json)
        return httpx.Response(
            200,
            json={"data": [{"embedding": [0.012, -0.034]}]},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(param2.httpx, "post", fake_post)

    param2.embed("Scheme text", is_query=False)

    assert "instruction" not in captured["json"]


def test_embed_live_wraps_invalid_response(monkeypatch):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "https://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    monkeypatch.setattr(
        param2.httpx,
        "post",
        lambda *args, **kwargs: httpx.Response(
            200,
            json={"data": []},
            request=httpx.Request("POST", "https://embedding.example/v1"),
        ),
    )

    with pytest.raises(param2.EmbeddingError, match="missing data"):
        param2.embed("नमस्ते", is_query=True)


def test_embed_live_rejects_zero_vector(monkeypatch):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "https://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    monkeypatch.setattr(
        param2.httpx,
        "post",
        lambda *args, **kwargs: httpx.Response(
            200,
            json={"data": [{"embedding": [0.0, 0.0]}]},
            request=httpx.Request("POST", "https://embedding.example/v1"),
        ),
    )

    with pytest.raises(param2.EmbeddingError, match="zero embedding"):
        param2.embed("नमस्ते", is_query=True)
