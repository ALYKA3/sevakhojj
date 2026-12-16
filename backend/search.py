import hashlib
import json

from . import config, param2
from .similarity import cosine


def load_schemes():
    schemes = json.loads(config.DATA.read_text(encoding="utf-8"))
    ids = [s["id"] for s in schemes]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate scheme ids")
    return schemes


def scheme_vectors(schemes):
    """Embed each scheme once; reuse until its text or the model changes."""
    cache = {}
    if config.CACHE.exists():
        cache = json.loads(config.CACHE.read_text())
    vectors, changed = [], False
    for s in schemes:
        text = " ".join(filter(None, [s["title"], s["description"],
                                      s.get("eligibility"), s.get("benefits")]))
        key = hashlib.sha256(f"{config.MODEL}|{text}".encode()).hexdigest()
        if key not in cache:
            cache[key] = param2.embed(text, is_query=False)
            changed = True
        vectors.append(cache[key])
    if changed:
        config.CACHE.write_text(json.dumps(cache))
    return vectors


def search(query, state=None, category=None, top_k=5):
    schemes = load_schemes()
    vectors = scheme_vectors(schemes)
    q = param2.embed(query, is_query=True)
    results = [
        {**s, "score": round(cosine(q, v), 4)}
        for s, v in zip(schemes, vectors)
        if (not state or s["state"] in (state, "All India"))
        and (not category or s["category"] == category)
    ]
    return sorted(results, key=lambda r: r["score"], reverse=True)[:top_k]
