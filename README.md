# SevaKhoj
Multilingual government-scheme search (BharatGen Embeddathon 2026).

**Status:** starter. The seed includes three nationally available schemes with official source links. Live Param 2 calls require `PARAM2_API_KEY` in `.env`; the endpoint and model are preconfigured.

Search works across English and Param 2 Embedding's 22 supported Indian languages. Users can select a summary language; non-English summaries are machine-translated drafts that need fluent-speaker review. Eligibility and application details remain in English and should be checked against the official source.

## Run (PowerShell, project root)
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
    Copy-Item .env.example .env
    .\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
Open http://127.0.0.1:8000

## Test and evaluate
    .\.venv\Scripts\python.exe -m pytest backend\tests
    .\.venv\Scripts\python.exe -m evaluation.run_evaluation

## How it works
React (CDN) -> FastAPI -> embedding -> cosine similarity -> ranked schemes.

## Model calls
Only `backend/param2.py`: one call per new or changed scheme (cached) and one per search.
Mock mode uses character trigrams (not AI). Remove it before submission.

## Before submitting
- [ ] Verify the live endpoint contract and confirm embedding caching is allowed
- [x] Replace sample records with official-source-linked scheme records and verification dates
- [ ] Label more queries, with a separate test set; add Precision@K, nDCG, latency
- [ ] Record dataset credits, real results and limitations here
