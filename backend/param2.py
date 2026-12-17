"""The only place a model is called."""
import hashlib
import math
from urllib.parse import urlparse

import httpx

from . import config


class EmbeddingError(Exception):
    pass


def embed_mock(text):
    """NOT AI. Character-trigram counts, only to test the app without the API."""
    vec = [0.0] * config.MOCK_EMBEDDING_DIMENSIONS
    t = f"  {text.lower()}  "
    for i in range(len(t) - 2):
        vec[int(hashlib.md5(t[i:i + 3].encode()).hexdigest(), 16) % 256] += 1
    return vec


def embed_live(text, *, is_query=False):
    try:
        parsed_url = urlparse(config.URL)
    except (TypeError, ValueError) as exc:
        raise EmbeddingError("PARAM2_URL must be a valid HTTPS URL") from exc
    if parsed_url.scheme != "https" or not parsed_url.netloc:
        raise EmbeddingError("PARAM2_URL must be a valid HTTPS URL")
    if not config.MODEL:
        raise EmbeddingError("PARAM2_MODEL must be set")
    if not config.API_KEY:
        raise EmbeddingError("PARAM2_API_KEY must be set")

    payload = {
        "model": config.MODEL,
        # BharatGen's published vLLM example uses an array for `input`.
        "input": [text],
    }
    # Param 2's retrieval recipe calls for an instruction on queries only;
    # passage/document embeddings should remain unprompted.
    if is_query:
        payload["instruction"] = "Retrieve text based on user query."
    try:
        response = httpx.post(
            config.URL,
            headers={
                "Authorization": f"Bearer {config.API_KEY}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=30.0,
        )
        response.raise_for_status()
    except (httpx.HTTPError, httpx.InvalidURL, ValueError) as e:
        raise EmbeddingError("Param 2 request failed") from e

    try:
        data = response.json()
    except ValueError as e:
        raise EmbeddingError("Param 2 returned invalid JSON") from e

    items = data.get("data") if isinstance(data, dict) else None
    if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
        raise EmbeddingError("Param 2 response must contain exactly one embedding item")
    embedding = items[0].get("embedding")
    if embedding is None:
        raise EmbeddingError("Param 2 response is missing data[0].embedding")

    if not isinstance(embedding, list) or not embedding:
        raise EmbeddingError("Param 2 returned an invalid embedding")
    try:
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            for value in embedding
        ):
            raise EmbeddingError("Param 2 returned an invalid embedding")
        vector = [float(value) for value in embedding]
    except (OverflowError, TypeError, ValueError) as e:
        raise EmbeddingError("Param 2 returned an invalid embedding") from e
    if len(vector) != config.EMBEDDING_DIMENSIONS:
        raise EmbeddingError(
            f"Param 2 returned {len(vector)} dimensions; expected {config.EMBEDDING_DIMENSIONS}"
        )
    if not any(value != 0 for value in vector):
        raise EmbeddingError("Param 2 returned a zero embedding")
    return vector


def embed(text, *, is_query: bool = False):
    if not isinstance(is_query, bool):
        raise TypeError("is_query must be a bool")
    if config.MODE == "mock":
        return embed_mock(text)
    if config.MODE == "live":
        return embed_live(text, is_query=is_query)
    raise EmbeddingError("PARAM2_MODE must be mock or live")
