# SevaKhoj
Multilingual government-scheme search (BharatGen Embeddathon 2026).

**Status:** prototype. The seed includes seven nationally available schemes with official source links. Live Param 2 calls require `PARAM2_API_KEY` in `.env`; the endpoint and model are preconfigured.

Search accepts English and Param 2 Embedding's 22 supported Indian languages. The result-language selector can show official Hindi excerpts where the catalog has them; other summaries fall back to English. Full eligibility, benefits, and application fields remain English. The Hindi excerpts are short passages copied from linked government sources, not generated translations. Confirm details against the official source.

## Frontend teammate setup (Windows)

Accept the GitHub repository invitation first. Install Git and Python, then open PowerShell and clone the frontend branch:

    git clone https://github.com/ALYKA3/sevakhojj.git
    cd sevakhojj
    git switch --track origin/frontend-work

Open the `sevakhojj` folder in VS Code. You can ask Copilot to walk you through this README or help with the frontend branch.

## Run locally (Windows)

Use Python 3.10 or newer. Dependencies have bounded major-version ranges in `backend/requirements.txt`; this checkout was tested with Python 3.14, FastAPI 0.168, Pydantic 2.14, HTTPX 0.29, NumPy 2.5, and pytest 9. The application uses Pydantic 2 validators, so a Pydantic 1 environment is unsupported.

Run these commands from the project root to create a virtual environment and install dependencies:

    python --version
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

On the first run, create a local environment file:

    Copy-Item .env.example .env
    notepad .env

The example configuration uses mock embeddings. To use live Param 2 embeddings, change `PARAM2_MODE=mock` to `PARAM2_MODE=live` and enter an API key after `PARAM2_API_KEY=`. Keep the configured URL and model. The `.env` file is local and must never be committed or shared in chat; share API keys only through an approved secure method and only if the provider permits it.

Configuration variables:

- `PARAM2_MODE`: `mock` (default in `.env.example`, no network calls) or `live`.
- `PARAM2_URL`, `PARAM2_MODEL`, `PARAM2_API_KEY`: the exact endpoint, model identifier, and key issued to the registered team. The event API's specific auth and model-alias contract still needs confirmation from the event briefing/docs.
- `SEARCH_MIN_SIMILARITY`: initial cosine cutoff (default `0.25`). This is uncalibrated; adjust only after evaluation on fluent-speaker-reviewed relevant and no-match queries.
- `DATABASE_URL`: PostgreSQL connection string. Set the local role and password as described below.
- `DATABASE_URL_UNPOOLED`: optional direct Neon connection used by Alembic migrations; application queries continue to use `DATABASE_URL`.

After completing the PostgreSQL setup below and importing the JSON seed, start the app:

    .\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload

Open http://127.0.0.1:8000. Each teammate runs their own local copy; using port 8000 on different computers is fine. Keep the terminal open while using the app, and press Ctrl+C there to stop it.

## Frontend branch workflow

Before starting work, get the latest frontend branch:

    git pull --ff-only origin frontend-work

After making frontend changes, review them, then commit and push:

    git add frontend
    git commit -m "Update frontend"
    git push

## Test and evaluate

    .\.venv\Scripts\python.exe -m pytest backend\tests
    $env:PARAM2_MODE = 'mock'; .\.venv\Scripts\python.exe -m evaluation.run_evaluation

The evaluator checks query/label IDs against the catalog and reports Hit Rate@1/@3, Precision@3, Recall@1/@3, MRR, nDCG@3, no-result accuracy, query latency, index-build latency, errors, and counts by language, language pair, query type, and split. It accepts human-reviewed `dev`, `validation`, and `holdout` splits; only records with `reviewed_by` contribute to quality metrics. Unreviewed records appear only under `unreviewed_pilot`, so pilot results are not presented as accuracy evidence. The seven current examples are unverified and only cover English, Hindi, and Marathi. `evaluation/language_review_template.csv` contains 440 blank review slots (20 per official language), not 440 tested queries. Fluent speakers must fill and verify each query and relevance label before it can count as evaluation evidence. Generated result files are local and ignored by Git.

### Evaluation snapshot (2026-12-17)

One live-mode smoke run on 2026-12-17 returned Recall@1 1.000, Recall@3 1.000, MRR 1.000, and nDCG@3 1.000 across seven queries; mean query latency was 184.27 ms and warm-cache indexing was 11.55 ms, with zero request errors. The sample was 1 English, 4 Hindi, and 2 Marathi queries (six cross-language pairs to English, one English-to-English). Every label is unverified; there is no held-out or no-result query. Treat these as tiny pilot checks, not semantic accuracy or broad language coverage. Live evaluation must only be run with approved event API access.

## How it works
React 18 (CDN) -> FastAPI -> PostgreSQL scheme catalog and embedding vectors -> Param 2 query embedding -> NumPy cosine similarity -> ranked schemes.

PostgreSQL is the primary runtime store. The checked-in JSON seed and local JSON embedding cache remain as import sources and are intentionally retained; the importer can be rerun safely.

## PostgreSQL setup (Windows 11 / PowerShell)

1. Install PostgreSQL for Windows from [postgresql.org/download/windows](https://www.postgresql.org/download/windows/). During installation, remember the password chosen for the `postgres` superuser.
2. In PowerShell, create the application database and restricted login (replace the example password locally; do not commit it):

       psql -U postgres -h localhost -d postgres
       CREATE ROLE sevakhoj LOGIN PASSWORD 'choose-a-local-password';
       CREATE DATABASE sevakhoj OWNER sevakhoj;
       \q

   The app role owns only its app database; do not use the `postgres` superuser in the app configuration.
3. Copy `.env.example` to `.env` if needed, then set `DATABASE_URL` in `.env`:

       DATABASE_URL=postgresql+pg8000://sevakhoj:URL_ENCODED_PASSWORD@localhost:5432/sevakhoj

   URL-encode special characters in the password. Never commit or paste `.env` contents.
   Neon connection URLs (`postgresql://...`) are accepted directly; the backend selects the pure-Python pg8000 driver and enables verified TLS when Neon supplies `sslmode=require`.

### Use the hosted Neon project

This repository is linked to the team's Neon `production` branch. Neon CLI stores the branch context in the ignored `.neon` file and the database connection variables in the ignored `.env`; do not commit either file. To connect another checkout, install dependencies, sign in to Neon CLI, link the existing project, then pull only the Postgres variables:

    neon link --org-id <org-id> --project-id <project-id> --no-env-pull --no-config -y
    neon env pull --file .env --service postgres

The env pull updates Neon variables while preserving existing Param 2 settings in `.env`. Apply migrations with `python -m alembic upgrade head` and import the checked-in catalog with `python -m database.import_json`.
4. From the repository root, install dependencies and apply the schema migration:

       .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
       .\.venv\Scripts\alembic.exe upgrade head
5. Import the existing scheme JSON and any valid cached vectors. The importer is safe to rerun and does not delete JSON files:

       .\.venv\Scripts\python.exe -m database.import_json

6. Start the API and check the database-backed health endpoint:

       .\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
       Invoke-RestMethod http://127.0.0.1:8000/api/health

The health endpoint returns HTTP 503 if PostgreSQL cannot be reached. If `DATABASE_URL` is absent, the app uses a PostgreSQL URL with a placeholder password; it does not silently fall back to JSON.

### Database architecture

- `schemes` stores the canonical English record and eligibility/application fields.
- `scheme_translations` stores translated titles/summaries with review status.
- `scheme_passages` stores source-linked language passages for retrieval.
- `scheme_embeddings` stores JSON numeric arrays, model/config identity, dimensions, and content hashes. NumPy computes cosine similarity in the app. pgvector is not required for this small corpus.

Foreign keys cascade child data when a scheme is deleted. The importer updates matching IDs and creates missing records; it does not delete database rows absent from the seed. Embeddings are keyed by scheme, model ID and content hash so stale vectors are not reused after content changes.

Database repository tests use an isolated in-memory SQLite database; they do not modify Neon. The linked Neon PostgreSQL database was verified on 2026-12-17: connection succeeded, Alembic revision `0001_initial` was applied, all five application tables were present, and the database contained 7 schemes, 7 embeddings, 5 translations, and 13 passages. Scheme IDs were unique, all embeddings referenced existing schemes, and all stored vectors had 2,048 dimensions. Search receives a SQLAlchemy session from FastAPI and loads schemes and cached embeddings through the PostgreSQL repository. This verification used the configured Neon credentials without printing them. Set `DATABASE_URL_UNPOOLED` when available to direct Alembic migrations to Neon’s direct connection; the application continues to use pooled `DATABASE_URL`.

## Data and freshness
The seven-record seed links to government portals or guidelines through `source_url`; the PM-JAY senior-citizen record is based on National Health Authority guidance. Some records include a short official Hindi title or excerpt in `localized.hi`, with its own `source_url`. PM SVANidhi also includes short official-language passages in Assamese, Bengali, Gujarati, Hindi, Kannada, Malayalam, Manipuri, Marathi, Odia, Punjabi, Tamil, Telugu, and Urdu under `multilingual_passages`; each links to a PIB release dated 2023-06-28. Those passages help multilingual retrieval and only describe the scheme's street-vendor context; they are not current benefit guidance. Other schemes have no localized text yet, and PM SVANidhi's full detail fields remain English. `last_verified` is a recorded check date, not a guarantee that a page or policy remains current. Verify each scheme's current details at its linked official source before acting. User-facing results do not make eligibility decisions.

The audit validates record structure, unique IDs, required fields, URL/date formats, language codes, translation provenance/review markers, and evaluation-label references. It does not independently establish that each scheme claim is still current or that every localized passage is accurate. All localized text and multilingual passages are marked `official-source-unreviewed`: linked to an official source, but not independently reviewed by a fluent speaker in this repository. No scheme fact or translation was certified by the structural checks.

## Model calls
Only `backend/param2.py` calls Param 2: one call per uncached scheme and one per search. Scheme cache identity includes mode, configured endpoint, model ID, dimensions, representation version, and exact embedded text, including available official language passages. Live vectors must contain 2,048 finite, nonzero values; this application does not request truncation. Mock embeddings use character trigrams (not AI), have a separate cache namespace, and are only a plumbing check. Cache files are derived data and malformed files are rebuilt.

For retrieval, Param 2's official model card documents an OpenAI-style `/v1/embeddings` request with `input` as a list, recommends the instruction `Retrieve text based on user query.` for query embeddings, and no instruction for document embeddings. The live adapter follows that format and distinction. The model card documents a 2,048-dimensional default. On 2026-12-17, one query embedding was requested using the existing live configuration; it returned one finite, nonzero 2,048-dimensional vector. This verifies that configured request/auth/model/response settings worked for that one call, not broader availability or reliability. See the [official Param 2 model card](https://huggingface.co/bharatgenai/Param2-Embedding-1.4B).

Search initially keeps a result only when cosine similarity is at least `SEARCH_MIN_SIMILARITY` (default `0.25`). This is an uncalibrated operational cutoff, not a probability or accuracy percentage. Calibrate it on reviewed relevant and no-match queries before relying on no-results behavior; the current seven-query pilot has no reviewed labels or no-match example. Users must still check the official scheme source; a similarity match never proves eligibility.

Recall@k is the fraction of labeled relevant schemes retrieved in the first k positions; Hit Rate@k reports whether any relevant scheme appears in those positions; Precision@3 divides relevant results in the top three by three; MRR is the reciprocal rank of the first relevant scheme; nDCG@3 discounts relevant schemes appearing lower in the top three. No-result accuracy is measured only when relevance labels are reviewed, including reviewed queries with no relevant schemes. These are binary-label metrics in the current evaluator. The `all` group contains only human-reviewed examples; `macro_language` averages language-group metrics so languages with more queries do not dominate. Unreviewed pilot metrics are isolated.

## Improving retrieval quality
- Keep the corpus accurate and focused: use official scheme titles, clear descriptions, eligibility, benefits and relevant application terms, each checked against the source.
- Evaluate with human-labeled queries and expected scheme IDs. Include cross-language and code-mixed queries; report Recall@3, MRR and nDCG@3 by language.
- Fix mislabeled or weak examples before changing ranking logic. Compare each change on the same labeled set and keep a separate holdout set for final reporting.
- Do not treat mock-mode scores as semantic-search results. Run live evaluation only with permitted event API access and report actual results and limitations.

Users can select two or three retrieved schemes and compare the catalog's verified fields side by side. Comparison is a convenience view only and does not assess eligibility.

## Before submitting
- [ ] Verify the live endpoint contract and confirm embedding caching is allowed
- [x] Replace sample records with official-source-linked scheme records and verification dates
- [ ] Have fluent speakers review all seven pilot labels, then build separate development and held-out sets
- [x] Add Recall@1, Recall@3, MRR, nDCG@3, latency, and grouped evaluation reporting
- [ ] Add dataset credits to the records
