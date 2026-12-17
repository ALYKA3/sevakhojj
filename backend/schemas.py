from pydantic import BaseModel, Field, field_validator


class SearchRequest(BaseModel):
    query: str = Field(max_length=500)
    state: str | None = None
    category: str | None = None

    @field_validator("query")
    @classmethod
    def not_blank(cls, v):
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Query is too short")
        return v


class Scheme(BaseModel):
    id: str
    title: str
    description: str
    summaries: dict[str, str]
    localized: dict[str, dict[str, str]] = {}
    multilingual_passages: dict[str, dict[str, str]] = {}
    eligibility: str | None = None
    benefits: str | None = None
    documents: list[str] = []
    application_process: str | None = None
    application_url: str | None = None
    source_url: str | None = None
    last_verified: str | None = None
    state: str
    category: str
    score: float


class SearchResponse(BaseModel):
    results: list[Scheme]
    total_results: int
    mode: str
