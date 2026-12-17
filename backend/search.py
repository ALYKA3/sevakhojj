import hashlib
import json
import logging
import math
import re
import threading
from datetime import date
from urllib.parse import urlparse

from . import config, param2
from .similarity import cosine

_CACHE_LOCK = threading.Lock()
_LANGUAGES = {
    "as", "bn", "brx", "doi", "gu", "hi", "kn", "ks", "kok", "mai",
    "ml", "mni", "mr", "ne", "or", "pa", "sa", "sat", "sd", "ta", "te", "ur",
}


class CatalogError(ValueError):
    """The bundled scheme catalog is missing or malformed."""


def scheme_embedding_text(s):
    fields = [
        ("Scheme", s.get("title")), ("Category", s.get("category")),
        ("Coverage", s.get("state")), ("Overview", s.get("description")),
        ("Eligibility", s.get("eligibility")), ("Benefits", s.get("benefits")),
        ("Documents", "; ".join(s.get("documents", []))),
        ("Application", s.get("application_process")),
    ]
    for language, localized in s.get("localized", {}).items():
        fields.append((f"Official {language} title", localized.get("title")))
        fields.append((f"Official {language} excerpt", localized.get("summary")))
    for language, passage in s.get("multilingual_passages", {}).items():
        fields.append((f"Official {language} passage", passage.get("text")))
    return "\n".join(f"{label}: {value}" for label, value in fields if value)


def scheme_cache_key(text):
    expected_dimension = config.MOCK_EMBEDDING_DIMENSIONS if config.MODE == "mock" else config.EMBEDDING_DIMENSIONS
    identity = json.dumps({
        "url": config.URL, "model": config.MODEL, "mode": config.MODE,
        "dimensions": expected_dimension, "representation": "scheme-fields-v4", "text": text,
    }, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def _valid_cached_vector(vector, expected_dimension):
    if not isinstance(vector, list) or len(vector) != expected_dimension:
        return False
    numeric = []
    for value in vector:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        try:
            value = float(value)
        except (OverflowError, TypeError, ValueError):
            return False
        if not math.isfinite(value):
            return False
        numeric.append(value)
    return any(value != 0 for value in numeric)


def _is_https_url(value):
    try:
        parsed = urlparse(value)
        return parsed.scheme == "https" and bool(parsed.netloc)
    except (TypeError, ValueError):
        return False


def _validate_scheme(scheme, position):
    prefix = f"Scheme record {position}"
    if not isinstance(scheme, dict):
        raise CatalogError(f"{prefix} must be an object")
    for field in (
        "id", "title", "description", "eligibility", "benefits",
        "application_process", "state", "category",
    ):
        if not isinstance(scheme.get(field), str) or not scheme[field].strip():
            raise CatalogError(f"{prefix} has a missing or invalid {field}")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", scheme["id"]):
        raise CatalogError(f"{prefix} has an invalid id")
    summaries = scheme.get("summaries")
    if not isinstance(summaries, dict) or not isinstance(summaries.get("en"), str) or not summaries["en"].strip():
        raise CatalogError(f"{prefix} must include a non-empty English summary")
    if any(language != "en" and language not in _LANGUAGES for language in summaries):
        raise CatalogError(f"{prefix} has an unsupported summary language")
    if not _is_https_url(scheme.get("source_url")) or not _is_https_url(scheme.get("application_url")):
        raise CatalogError(f"{prefix} must include HTTPS source and application URLs")
    try:
        date.fromisoformat(scheme.get("last_verified", ""))
    except (TypeError, ValueError) as exc:
        raise CatalogError(f"{prefix} has an invalid last_verified date") from exc
    documents = scheme.get("documents")
    if not isinstance(documents, list) or any(not isinstance(item, str) or not item.strip() for item in documents):
        raise CatalogError(f"{prefix} documents must be a list of non-empty strings")

    for field in ("eligibility", "benefits", "application_process"):
        value = scheme.get(field)
        if value is not None and not isinstance(value, str):
            raise CatalogError(f"{prefix} has an invalid {field}")

    localized = scheme.get("localized", {})
    if not isinstance(localized, dict):
        raise CatalogError(f"{prefix} localized content must be an object")
    for language, item in localized.items():
        if language not in _LANGUAGES or not isinstance(item, dict):
            raise CatalogError(f"{prefix} has invalid localized content for {language}")
        if not any(isinstance(item.get(field), str) and item[field].strip() for field in ("title", "summary")):
            raise CatalogError(f"{prefix} localized content for {language} is empty")
        if not _is_https_url(item.get("source_url")):
            raise CatalogError(f"{prefix} localized content for {language} has no HTTPS source")
        if item.get("review_status") not in {"official-source-unreviewed", "human-reviewed"}:
            raise CatalogError(f"{prefix} localized content for {language} has no review status")
        if item["review_status"] == "human-reviewed":
            if not isinstance(item.get("reviewed_by"), str) or not item["reviewed_by"].strip():
                raise CatalogError(f"{prefix} localized content for {language} has no reviewer")
            try:
                date.fromisoformat(item.get("reviewed_on", ""))
            except (TypeError, ValueError) as exc:
                raise CatalogError(f"{prefix} localized content for {language} has no review date") from exc

    passages = scheme.get("multilingual_passages", {})
    if not isinstance(passages, dict):
        raise CatalogError(f"{prefix} multilingual passages must be an object")
    for language, item in passages.items():
        if language not in _LANGUAGES or not isinstance(item, dict):
            raise CatalogError(f"{prefix} has invalid multilingual passage for {language}")
        if not isinstance(item.get("text"), str) or not item["text"].strip():
            raise CatalogError(f"{prefix} multilingual passage for {language} is empty")
        if not _is_https_url(item.get("source_url")):
            raise CatalogError(f"{prefix} multilingual passage for {language} has no HTTPS source")
        if item.get("review_status") not in {"official-source-unreviewed", "human-reviewed"}:
            raise CatalogError(f"{prefix} multilingual passage for {language} has no review status")
        if item["review_status"] == "human-reviewed":
            if not isinstance(item.get("reviewed_by"), str) or not item["reviewed_by"].strip():
                raise CatalogError(f"{prefix} multilingual passage for {language} has no reviewer")
            try:
                date.fromisoformat(item.get("reviewed_on", ""))
            except (TypeError, ValueError) as exc:
                raise CatalogError(f"{prefix} multilingual passage for {language} has no review date") from exc
        try:
            date.fromisoformat(item.get("source_date", ""))
        except (TypeError, ValueError) as exc:
            raise CatalogError(f"{prefix} multilingual passage for {language} has an invalid source date") from exc


def load_schemes():
    try:
        schemes = json.loads(config.DATA.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CatalogError("The scheme catalog could not be read") from exc
    if not isinstance(schemes, list) or not schemes:
        raise CatalogError("The scheme catalog must be a non-empty list")
    for position, scheme in enumerate(schemes, 1):
        _validate_scheme(scheme, position)
    ids = [s["id"] for s in schemes]
    if len(ids) != len(set(ids)):
        raise CatalogError("The scheme catalog contains duplicate ids")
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
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                # The cache is derived data and can be safely rebuilt.
                cache = {}
        expected_dimension = (
            config.MOCK_EMBEDDING_DIMENSIONS
            if config.MODE == "mock"
            else config.EMBEDDING_DIMENSIONS
        )
        unfiltered_cache = cache
        cache = {
            key: vector for key, vector in cache.items()
            if isinstance(key, str) and _valid_cached_vector(vector, expected_dimension)
        }
        vectors, changed = [], cache != unfiltered_cache
        for s in schemes:
            text = scheme_embedding_text(s)
            key = scheme_cache_key(text)
            if not _valid_cached_vector(cache.get(key), expected_dimension):
                cache[key] = param2.embed(text, is_query=False)
                if not _valid_cached_vector(cache[key], expected_dimension):
                    raise param2.EmbeddingError("Param 2 returned an invalid scheme embedding")
                changed = True
            vectors.append(cache[key])
        if changed:
            temporary = config.CACHE.with_suffix(config.CACHE.suffix + ".tmp")
            try:
                config.CACHE.parent.mkdir(parents=True, exist_ok=True)
                temporary.write_text(json.dumps(cache, allow_nan=False), encoding="utf-8")
                temporary.replace(config.CACHE)
            except OSError:
                # The vectors just computed are usable for this request even if
                # the optional derived-data cache is not writable.
                logging.warning("Scheme embedding cache could not be saved")
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
        return vectors


def search(query, state=None, category=None, top_k=5, session=None):
    if session is None:
        schemes = load_schemes()
    else:
        from .repository import get_schemes
        schemes = get_schemes(session, state, category)
    eligible_schemes = [
        s for s in schemes
        if (not state or s["state"] in (state, "All India"))
        and (not category or s["category"] == category)
    ]
    if not eligible_schemes:
        return []
    if session is None:
        vectors = scheme_vectors(eligible_schemes)
    else:
        from .repository import get_embedding, save_embedding
        vectors = []
        for scheme in eligible_schemes:
            text = scheme_embedding_text(scheme)
            cached = get_embedding(session, scheme["id"], text)
            vector = cached.vector if cached else param2.embed(text, is_query=False)
            if not _valid_cached_vector(vector, config.EMBEDDING_DIMENSIONS if config.MODE == "live" else config.MOCK_EMBEDDING_DIMENSIONS):
                raise param2.EmbeddingError("Stored scheme embedding is invalid")
            if cached is None:
                save_embedding(session, scheme["id"], text, vector)
            vectors.append(vector)
        session.commit()
    q = param2.embed(query, is_query=True)
    expected_dimension = (
        config.MOCK_EMBEDDING_DIMENSIONS
        if config.MODE == "mock"
        else config.EMBEDDING_DIMENSIONS
    )
    if not _valid_cached_vector(q, expected_dimension):
        raise param2.EmbeddingError("Param 2 returned an invalid query embedding")
    if any(not _valid_cached_vector(vector, expected_dimension) for vector in vectors):
        raise param2.EmbeddingError("Param 2 returned inconsistent embedding dimensions")
    try:
        results = [
            {**s, "score": round(cosine(q, v), 4)}
            for s, v in zip(eligible_schemes, vectors)
        ]
    except ValueError as exc:
        raise param2.EmbeddingError("Param 2 returned invalid or inconsistent vectors") from exc
    results = [result for result in results if result["score"] >= config.MIN_SIMILARITY]
    return sorted(results, key=lambda r: r["score"], reverse=True)[:top_k]
