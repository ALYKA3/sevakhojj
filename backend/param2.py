"""The only place a model is called."""
import hashlib
import math

import httpx

from . import config


class EmbeddingError(Exception):
    pass


def embed_mock(text):
    """NOT AI. Character-trigram counts, only to test the app without the API."""
    vec = [0.0] * 256
    t = f"  {text.lower()}  "
    for i in range(len(t) - 2):
        vec[int(hashlib.md5(t[i:i + 3].encode()).hexdigest(), 16) % 256] += 1
    return vec


def embed_live(text, *, is_query=False):
    if not config.URL:
        raise EmbeddingError("PARAM2_URL must be set")
    if not config.API_KEY:
        raise EmbeddingError("PARAM2_API_KEY must be set")

    payload = {
        "model": config.MODEL or "param2-embedding",
        "input": text,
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

    try:
        embedding = data["data"][0]["embedding"]
    except (KeyError, IndexError, TypeError) as e:
        raise EmbeddingError("Param 2 response is missing data[0].embedding") from e

    if (
        not isinstance(embedding, list)
        or not embedding
        or any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            for value in embedding
        )
    ):
        raise EmbeddingError("Param 2 returned an invalid embedding")
    vector = [float(value) for value in embedding]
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
