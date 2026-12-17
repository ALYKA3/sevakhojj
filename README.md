# SevaKhoj
Multilingual government-scheme search (BharatGen Embeddathon 2026).

**Status: prototype; not ready for final submission.** The live end-to-end journey works for several tested queries, but an unrelated query still returns schemes, the only evaluation set has seven unverified labels, and only English, Hindi, and Marathi are represented in it.

## Problem and solution

People often know what help they need but not the name of the government scheme. SevaKhoj accepts a natural-language need and retrieves relevant entries from a small, source-linked scheme catalog. It is a discovery aid, not an eligibility checker or an official government service.

Param 2 Embedding creates the query vector. The FastAPI backend loads scheme records and cached vectors from Neon PostgreSQL, computes NumPy cosine similarity, applies the configured cutoff, and returns ranked cards to the React 18 CDN frontend. Param 2 is the only AI model used by the product. The catalog currently has seven India-wide schemes.

**Technology:** React 18 via CDN, Python, FastAPI, Param 2 Embedding, SQLAlchemy/Alembic, Neon PostgreSQL, and NumPy.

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

### Latest evaluation snapshot (2026-12-17)

The latest seven-query live pilot used the checked-in JSON catalog and local embedding cache (the evaluator does not pass a Neon session). It covered 1 English, 4 Hindi, and 2 Marathi queries; 6 were marked cross-language and 1 same-language. There were 0 request errors. Mean query latency was 495.99 ms and warm cache/index setup took 36.98 ms. Against the current tentative labels, the pilot reported Recall@1 0.857, Recall@3 1.000, MRR 0.929, and nDCG@3 0.947. **All seven labels are unverified**, so these numbers are smoke-test outputs, not retrieval-quality evidence. There are 0 human-reviewed queries and no held-out, no-result, or code-mixed entry in this evaluation file. The Hindi farming query ranked PM-SVANidhi above its tentative PM-KISAN label, a visible top-result miss.

The live FastAPI UI was also exercised against Neon: a code-mixed farming query returned PM-KISAN first; a Bengali housing query returned PMAY-U 2.0 first; and the empty API query was rejected with HTTP 422. An unrelated “gaming laptop” query returned five schemes, so live no-result behavior **failed**. These individual queries have no human-reviewed relevance labels. The two TestClient timing samples (about 7.6 s for Hindi and 6.1 s for Bengali) include client and connection startup and are not clean endpoint latency measurements; no P95 or component-level timing has been measured.

The team reports manually entering test queries in all 22 supported languages. No per-language query/result log or relevance labels were provided, so this records input coverage only; it does not establish that results were relevant or that all 22 languages work reliably.

### Demonstration queries and evidence

No query in the checked-in evaluation set has a human-verified expected scheme. The IDs below are tentative labels from the existing pilot, not verified answers. For a demo, show the observed first result and explain that users must confirm details at the linked official source.

| Example | Query | Tentative scheme ID | Observed behavior |
|---|---|---|---|
| English | My daughter is starting college and needs a merit-based scholarship | `pm-usp-csss` | Pilot ranked this first |
| Hindi, cross-language | मुझे खेती के लिए आर्थिक मदद चाहिए | `pm-kisan` | Pilot ranked PM-SVANidhi first and PM-KISAN second |
| Marathi, cross-language | मला घर बांधण्यासाठी मदत हवी आहे | `pmay-u-2` | Pilot ranked this first |
| Bengali | আমার বাড়ি নির্মাণের জন্য সরকারি সহায়তা দরকার | `pmay-u-2` (manual expectation) | Live API returned PMAY-U 2.0 first |
| Code-mixed | Mujhe kheti ke liye government help chahiye | `pm-kisan` (manual expectation) | Browser search returned PM-KISAN first |
| Irrelevant control | I want a new gaming laptop recommendation | None expected | **Failed:** live search returned five schemes |

Only English, Hindi, and Marathi are in the pilot file. Bengali and code-mixed examples are one-off manual smoke checks, not evaluation data. Do not describe any of these as human-validated recommendations.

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
The seven records link to official scheme portals, ministry guidelines, or National Health Authority/Press Information Bureau sources. The checked-in records carry a `last_verified` date of 2026-12-17; this records a source check, not a guarantee that a rule, deadline, or page remains current. The official sources reviewed include the [National Scholarship Portal](https://scholarships.gov.in/), [PM-KISAN](https://pmkisan.gov.in/), [PMAY-U 2.0](https://pmaymis.gov.in/PMAYMIS2_2024/PmayFAQ.aspx), [PMUY](https://www.pmuy.gov.in/faq.html), [PM Vishwakarma guidelines](https://www.dcmsme.gov.in/PMV-Ebook/PMV.pdf), [PM SVANidhi PIB guidance](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2267102&lang=1&reg=3), and [NHA senior-citizen PM-JAY FAQs](https://nha.gov.in/img/resources/English_FAQs_related_to_the_benefits_for_senior_citizens.pdf). Scheme records intentionally direct users to current official details rather than hard-coding most benefit amounts or dates.

The seed contains a Hindi localized title or excerpt for selected schemes. PM SVANidhi has official-source passages in Assamese, Bengali, Gujarati, Hindi, Kannada, Malayalam, Manipuri, Marathi, Odia, Punjabi, Tamil, Telugu, and Urdu. That is 13 language codes in source passages, not full catalog translations. Bodo, Dogri, Kashmiri, Konkani, Maithili, Nepali, Sanskrit, Santali, and Sindhi have no localized passage in this seed. The full eligibility, benefits, documents, and application fields are English. Localized records are marked `official-source-unreviewed`; they have not been independently checked by fluent reviewers. Users must confirm current information at the linked government source. Similarity does not determine eligibility.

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
- [x] Verify that the configured live request returned a valid 2,048-dimensional Param 2 vector and that the model is called only from `backend/param2.py`.
- [x] Verify the Neon connection, migrated schema, imported scheme rows, and database-backed health endpoint.
- [x] Keep the React CDN frontend, FastAPI backend, and Neon PostgreSQL architecture.
- [ ] Fix no-result behavior using fluent-reviewed validation queries; do not change the similarity cutoff without this evidence.
- [ ] Have fluent speakers review the seven pilot labels and all localized passages.
- [ ] Replace the 440 blank language-review slots with at least 20 real queries per supported language, human-reviewed labels, and distinct development, validation, and held-out splits.
- [ ] Add code-mixed and truly irrelevant examples to the reviewed evaluation data; retest duplicates, filters, and no-result behavior.
- [ ] Measure Neon-backed endpoint latency consistently, including median and P95, without mixing in TestClient startup time.
- [ ] Confirm the event-specific Param 2 API contract and embedding-cache permission from the organizer briefing.
- [ ] Check GitHub Actions secret names/settings in repository settings; local source review cannot inspect or attest to those hosted settings.

**Submission readiness: Not ready.** The live path and basic UI work, but the observed false-positive result for an unrelated query is a release blocker. The 440 multilingual rows are blank review slots, not tests; 0/22 languages have reviewed evaluation coverage. No no-result calibration or independent reviewer sign-off is available. Fixing the ranking cutoff now would be arbitrary and risks hiding relevant schemes.

## Vercel deployment

The app is a single FastAPI deployment: it serves the React 18 CDN frontend and `/api/*` routes from the same origin. Vercel loads `backend.main:app` using the root `pyproject.toml`; root `requirements.txt` lists only the runtime dependencies. Set these environment variables in the Vercel project before deploying:

- `PARAM2_MODE=live`
- `PARAM2_URL` and `PARAM2_MODEL` using the exact values issued for the event API
- `PARAM2_API_KEY` as a Vercel secret
- `DATABASE_URL` using the Neon pooled connection string

`DATABASE_URL_UNPOOLED` is only needed for running Alembic migrations; don't configure or use it at request time unless the deployment process explicitly runs migrations. Never put secrets in frontend code, Git, a public issue, or a deployment bundle; `.vercelignore` excludes local env files. After deployment, verify `/api/health`, a live search, and an irrelevant-query no-results case. The current prototype's no-results behavior previously failed for an unrelated query, so deployment alone does not resolve that retrieval-quality limitation.
