import hashlib
import json
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from . import config
from .models import Scheme, SchemeEmbedding, SchemePassage, SchemeTranslation
from .search import scheme_embedding_text


def model_id() -> str:
    return f"{config.MODE}:{config.MODEL or 'mock-trigram'}"


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def get_schemes(session: Session, state=None, category=None) -> list[dict]:
    statement = select(Scheme).where(Scheme.status == "active").options(
        selectinload(Scheme.translations), selectinload(Scheme.embeddings)
    )
    if category:
        statement = statement.where(Scheme.category == category)
    if state:
        statement = statement.where(Scheme.region.in_([state, "All India"]))
    records = session.scalars(statement).all()
    results = []
    for row in records:
        localized = {
            item.language_code: {key: value for key, value in {
                "title": item.title,
                "summary": item.description,
                "source_url": item.source_url,
                "review_status": item.review_status,
            }.items() if value is not None}
            for item in row.translations
        }
        passages = {}
        for item in session.scalars(select(SchemePassage).where(SchemePassage.scheme_id == row.id)):
            passages[item.language_code] = {
                "text": item.text, "source_url": item.source_url,
                "source_date": item.source_date.isoformat() if item.source_date else None,
                "review_status": item.review_status,
            }
        results.append({
            "id": row.id, "title": row.title, "description": row.description,
            "summaries": {"en": row.summary_en}, "localized": localized,
            "multilingual_passages": passages, "eligibility": row.eligibility,
            "benefits": row.benefits, "documents": row.documents,
            "application_process": row.application_process,
            "application_url": row.application_url, "source_url": row.source_url,
            "last_verified": row.last_verified.isoformat(), "state": row.region,
            "category": row.category, "status": row.status,
        })
    return results


def get_embedding(session: Session, scheme_id: str, text: str):
    key = content_hash(text)
    return session.scalar(select(SchemeEmbedding).where(
        SchemeEmbedding.scheme_id == scheme_id,
        SchemeEmbedding.model_id == model_id(),
        SchemeEmbedding.content_hash == key,
    ))


def save_embedding(session: Session, scheme_id: str, text: str, vector: list[float]) -> None:
    key = content_hash(text)
    item = get_embedding(session, scheme_id, text)
    if item:
        item.vector = vector
        item.dimensions = len(vector)
    else:
        session.add(SchemeEmbedding(
            scheme_id=scheme_id, model_id=model_id(), content_hash=key,
            dimensions=len(vector), vector=vector,
        ))


def upsert_scheme(session: Session, raw: dict) -> None:
    row = session.get(Scheme, raw["id"])
    created = row is None
    values = {
        "title": raw["title"], "description": raw["description"],
        "summary_en": raw["summaries"]["en"], "category": raw["category"],
        "region": raw["state"], "status": raw.get("status", "active"),
        "source_url": raw["source_url"], "application_url": raw["application_url"],
        "last_verified": date.fromisoformat(raw["last_verified"]),
        "eligibility": raw["eligibility"], "benefits": raw["benefits"],
        "documents": raw["documents"], "application_process": raw["application_process"],
    }
    if row is None:
        row = Scheme(id=raw["id"], **values)
        session.add(row)
    else:
        for key, value in values.items():
            setattr(row, key, value)
    session.flush()
    for language, item in raw.get("localized", {}).items():
        translation = session.scalar(select(SchemeTranslation).where(
            SchemeTranslation.scheme_id == raw["id"], SchemeTranslation.language_code == language))
        values = {"title": item.get("title"), "description": item.get("summary"),
                  "source_url": item["source_url"], "review_status": item["review_status"]}
        if translation is None:
            session.add(SchemeTranslation(scheme_id=raw["id"], language_code=language, **values))
        else:
            for key, value in values.items():
                setattr(translation, key, value)
    for language, item in raw.get("multilingual_passages", {}).items():
        passage = session.scalar(select(SchemePassage).where(
            SchemePassage.scheme_id == raw["id"], SchemePassage.language_code == language,
            SchemePassage.section == "overview"))
        values = {"text": item["text"], "source_url": item["source_url"],
                  "source_date": date.fromisoformat(item["source_date"]),
                  "review_status": item["review_status"]}
        if passage is None:
            session.add(SchemePassage(scheme_id=raw["id"], language_code=language,
                                      section="overview", **values))
        else:
            for key, value in values.items():
                setattr(passage, key, value)
    return created


def scheme_text(scheme: dict) -> str:
    return scheme_embedding_text(scheme)
