"""Idempotently import the checked-in JSON catalog and valid local vectors."""
import json
import logging
from pathlib import Path

from backend import config, database, repository, search

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")


def run_import(data_path: Path | None = None, cache_path: Path | None = None, session_factory=None):
    data_path = data_path or config.DATA
    cache_path = cache_path or config.CACHE
    records = json.loads(data_path.read_text(encoding="utf-8"))
    cache = {}
    if cache_path.exists():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            logging.warning("Embedding cache is malformed; continuing without cached vectors")
    if not isinstance(cache, dict):
        cache = {}

    summary = {"imported": 0, "inserted": 0, "updated": 0, "skipped": 0,
               "failed": 0, "embeddings_imported": 0, "embedding_skipped": 0}
    seen = set()
    session_factory = session_factory or database.SessionLocal
    with session_factory() as session:
        for position, raw in enumerate(records, 1):
            try:
                search._validate_scheme(raw, position)
                scheme_id = raw["id"]
                if scheme_id in seen:
                    raise ValueError(f"duplicate id in source file: {scheme_id}")
                seen.add(scheme_id)
                created = repository.upsert_scheme(session, raw)
                text = repository.scheme_text(raw)
                vector = cache.get(search.scheme_cache_key(text))
                if vector is None:
                    summary["embedding_skipped"] += 1
                elif not search._valid_cached_vector(vector, config.MOCK_EMBEDDING_DIMENSIONS if config.MODE == "mock" else config.EMBEDDING_DIMENSIONS):
                    summary["embedding_skipped"] += 1
                    logging.warning("Invalid cached vector skipped for scheme %s", scheme_id)
                else:
                    repository.save_embedding(session, scheme_id, text, vector)
                    summary["embeddings_imported"] += 1
                session.commit()
                summary["imported"] += 1
                summary["inserted" if created else "updated"] += 1
            except Exception as exc:
                session.rollback()
                summary["failed"] += 1
                logging.error("Record %s failed validation/import (%s)", position, type(exc).__name__)
        # Safe to rerun: inserts are upserts and vectors have a unique content key.
        logging.info("Import summary: %s", summary)
    return summary


if __name__ == "__main__":
    run_import()
