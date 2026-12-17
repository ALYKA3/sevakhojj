import hashlib
import json
import math
import threading

from . import config, param2
from .similarity import cosine

_CACHE_LOCK = threading.Lock()


def _valid_cached_vector(vector):
    return (
        isinstance(vector, list)
        and bool(vector)
        and all(
            not isinstance(value, bool)
            and isinstance(value, (int, float))
            and math.isfinite(value)
            for value in vector
        )
        and any(value != 0 for value in vector)
    )


def load_schemes():
    schemes = json.loads(config.DATA.read_text(encoding="utf-8"))
    ids = [s["id"] for s in schemes]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate scheme ids")
    return schemes


def scheme_vectors(schemes):
    """Embed each scheme once; reuse only for the same endpoint, model, and text."""
    with _CACHE_LOCK:
        cache = {}
        if config.CACHE.exists():
            try:
                cache = json.loads(config.CACHE.read_text(encoding="utf-8"))
                if not isinstance(cache, dict):
                    cache = {}
            except (OSError, json.JSONDecodeError):
                # The cache is derived data and can be safely rebuilt.
                cache = {}
        vectors, changed = [], False
        for s in schemes:
            fields = [
                ("Scheme", s.get("title")),
                ("Category", s.get("category")),
                ("Coverage", s.get("state")),
                ("Overview", s.get("description")),
                ("Eligibility", s.get("eligibility")),
                ("Benefits", s.get("benefits")),
                ("Documents", "; ".join(s.get("documents", []))),
                ("Application", s.get("application_process")),
            ]
            for language, localized in s.get("localized", {}).items():
                fields.append((f"Official {language} title", localized.get("title")))
                fields.append((f"Official {language} excerpt", localized.get("summary")))
            for language, passage in s.get("multilingual_passages", {}).items():
                fields.append((f"Official {language} passage", passage.get("text")))
            text = "\n".join(f"{label}: {value}" for label, value in fields if value)
            identity = json.dumps(
                {
                    "url": config.URL,
                    "model": config.MODEL or "param2-embedding",
                    "representation": "scheme-fields-v4",
                    "text": text,
                },
                ensure_ascii=False,
                sort_keys=True,
            )
            key = hashlib.sha256(identity.encode("utf-8")).hexdigest()
            if not _valid_cached_vector(cache.get(key)):
                cache[key] = param2.embed(text, is_query=False)
                changed = True
            vectors.append(cache[key])
        if changed:
            try:
                config.CACHE.parent.mkdir(parents=True, exist_ok=True)
                temporary = config.CACHE.with_suffix(config.CACHE.suffix + ".tmp")
                temporary.write_text(json.dumps(cache), encoding="utf-8")
                temporary.replace(config.CACHE)
            except OSError as exc:
                raise param2.EmbeddingError("Scheme embedding cache could not be saved") from exc
        return vectors


def search(query, state=None, category=None, top_k=5):
    schemes = load_schemes()
    eligible_schemes = [
        s for s in schemes
        if (not state or s["state"] in (state, "All India"))
        and (not category or s["category"] == category)
    ]
    if not eligible_schemes:
        return []
    vectors = scheme_vectors(eligible_schemes)
    q = param2.embed(query, is_query=True)
    if any(len(vector) != len(q) for vector in vectors):
        raise param2.EmbeddingError("Param 2 returned inconsistent embedding dimensions")
    try:
        results = [
            {**s, "score": round(cosine(q, v), 4)}
            for s, v in zip(eligible_schemes, vectors)
        ]
    except ValueError as exc:
        raise param2.EmbeddingError("Param 2 returned invalid or inconsistent vectors") from exc
    return sorted(results, key=lambda r: r["score"], reverse=True)[:top_k]
