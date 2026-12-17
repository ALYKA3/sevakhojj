import httpx
import json
import pytest

from backend import config, param2


def test_embed_accepts_query_flag_in_mock_mode(monkeypatch):
    monkeypatch.setattr(config, "MODE", "mock")

    assert len(param2.embed("नमस्ते", is_query=True)) == config.MOCK_EMBEDDING_DIMENSIONS


def test_embed_live_uses_configured_request(monkeypatch):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "https://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    monkeypatch.setattr(config, "EMBEDDING_DIMENSIONS", 2)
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
        "input": ["नमस्ते"],
        "instruction": "Retrieve text based on user query.",
    }
    assert captured["timeout"] == 30.0


def test_embed_live_does_not_instruct_documents(monkeypatch):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "https://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    monkeypatch.setattr(config, "EMBEDDING_DIMENSIONS", 2)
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
    monkeypatch.setattr(config, "EMBEDDING_DIMENSIONS", 2)
    monkeypatch.setattr(
        param2.httpx,
        "post",
        lambda *args, **kwargs: httpx.Response(
            200,
            json={"data": []},
            request=httpx.Request("POST", "https://embedding.example/v1"),
        ),
    )

    with pytest.raises(param2.EmbeddingError, match="exactly one embedding item"):
        param2.embed("नमस्ते", is_query=True)


def test_embed_live_rejects_zero_vector(monkeypatch):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "https://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    monkeypatch.setattr(config, "EMBEDDING_DIMENSIONS", 2)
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


@pytest.mark.parametrize("embedding", [[float("nan"), 0.0], [float("inf"), 0.0], [True, 0.0], [1.0]])
def test_embed_live_rejects_nonfinite_or_wrong_dimension_vectors(monkeypatch, embedding):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "https://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    monkeypatch.setattr(config, "EMBEDDING_DIMENSIONS", 2)
    monkeypatch.setattr(
        param2.httpx,
        "post",
        lambda *args, **kwargs: httpx.Response(
            200,
            content=json.dumps({"data": [{"embedding": embedding}]}, allow_nan=True).encode("utf-8"),
            request=httpx.Request("POST", "https://embedding.example/v1"),
        ),
    )

    with pytest.raises(param2.EmbeddingError, match="invalid embedding|dimensions"):
        param2.embed("query", is_query=True)


def test_embed_live_handles_http_timeout(monkeypatch):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "https://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    monkeypatch.setattr(config, "EMBEDDING_DIMENSIONS", 2)

    def timeout(*args, **kwargs):
        raise httpx.TimeoutException("private endpoint details")

    monkeypatch.setattr(param2.httpx, "post", timeout)

    with pytest.raises(param2.EmbeddingError, match="request failed"):
        param2.embed("query", is_query=True)


def test_embed_live_handles_http_status_errors(monkeypatch):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "https://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    monkeypatch.setattr(config, "EMBEDDING_DIMENSIONS", 2)
    monkeypatch.setattr(param2.httpx, "post", lambda *args, **kwargs: httpx.Response(
        503, json={"error": "unavailable"}, request=httpx.Request("POST", config.URL)))

    with pytest.raises(param2.EmbeddingError, match="request failed"):
        param2.embed("query", is_query=True)


def test_embed_live_retries_rate_limit_then_succeeds(monkeypatch):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "https://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    monkeypatch.setattr(config, "EMBEDDING_DIMENSIONS", 2)
    responses = [
        httpx.Response(429, headers={"Retry-After": "0"}, request=httpx.Request("POST", config.URL)),
        httpx.Response(200, json={"data": [{"embedding": [0.5, 0.5]}]}, request=httpx.Request("POST", config.URL)),
    ]
    calls = []
    monkeypatch.setattr(param2, "_retry_delay", lambda *args: 0)
    monkeypatch.setattr(param2.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(param2.httpx, "post", lambda *args, **kwargs: calls.append(1) or responses.pop(0))

    assert param2.embed("query", is_query=True) == [0.5, 0.5]
    assert len(calls) == 2


def test_embed_live_does_not_retry_authentication_errors(monkeypatch):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "https://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    calls = []
    monkeypatch.setattr(param2.httpx, "post", lambda *args, **kwargs: calls.append(1) or httpx.Response(
        401, request=httpx.Request("POST", config.URL)))

    with pytest.raises(param2.EmbeddingError, match="request failed"):
        param2.embed("query", is_query=True)
    assert len(calls) == 1


def test_embed_live_handles_non_json_response(monkeypatch):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "https://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    monkeypatch.setattr(config, "EMBEDDING_DIMENSIONS", 2)
    monkeypatch.setattr(param2.httpx, "post", lambda *args, **kwargs: httpx.Response(
        200, content=b"not-json", request=httpx.Request("POST", config.URL)))

    with pytest.raises(param2.EmbeddingError, match="invalid JSON"):
        param2.embed("query", is_query=True)


def test_embed_live_rejects_non_https_endpoint(monkeypatch):
    monkeypatch.setattr(config, "MODE", "live")
    monkeypatch.setattr(config, "URL", "http://embedding.example/v1")
    monkeypatch.setattr(config, "MODEL", "param2-embedding")
    monkeypatch.setattr(config, "API_KEY", "test-key")
    monkeypatch.setattr(param2.httpx, "post", lambda *args, **kwargs: pytest.fail("request sent over HTTP"))

    with pytest.raises(param2.EmbeddingError, match="HTTPS"):
        param2.embed("query", is_query=True)


def test_mock_mode_does_not_call_live_api(monkeypatch):
    monkeypatch.setattr(config, "MODE", "mock")
    monkeypatch.setattr(param2, "embed_live", lambda *args, **kwargs: pytest.fail("live API called"))

    vector = param2.embed("query")

    assert len(vector) == config.MOCK_EMBEDDING_DIMENSIONS
