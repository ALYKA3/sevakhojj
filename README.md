# SevaKhoj
Multilingual government-scheme search (BharatGen Embeddathon 2026).

**Status:** prototype. The seed includes six nationally available schemes with official source links. Live Param 2 calls require `PARAM2_API_KEY` in `.env`; the endpoint and model are preconfigured.

Search accepts English and Param 2 Embedding's 22 supported Indian languages. Scheme details are currently shown in English; no non-English scheme summaries are considered reviewed. Confirm eligibility and application details against the official source.

## Frontend teammate setup (Windows)

Accept the GitHub repository invitation first. Install Git and Python, then open PowerShell and clone the frontend branch:

    git clone https://github.com/ALYKA3/sevakhojj.git
    cd sevakhojj
    git switch --track origin/frontend-work

Open the `sevakhojj` folder in VS Code. You can ask Copilot to walk you through this README or help with the frontend branch.

## Run locally (Windows)

Run these commands from the project root to create a virtual environment and install dependencies:

    python --version
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

On the first run, create a local environment file:

    Copy-Item .env.example .env
    notepad .env

The example configuration uses mock embeddings. To use live Param 2 embeddings, change `PARAM2_MODE=mock` to `PARAM2_MODE=live` and enter an API key after `PARAM2_API_KEY=`. Keep the configured URL and model. The `.env` file is local and must never be committed or shared in chat; share API keys only through an approved secure method and only if the provider permits it.

Start the app:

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

The evaluator checks query/label IDs against the catalog and reports Recall@1, Recall@3, MRR, nDCG@3, mean latency, errors, and counts by language, language pair, query type, and split. The six current examples have unverified labels, no held-out split, and no no-result cases; they are smoke-test candidates, not evidence of general retrieval quality. Review labels with fluent speakers and add held-out examples before making quality claims. Generated result files are local and ignored by Git.

### Evaluation snapshot (2026-12-17)

One live-mode run returned Recall@1 1.000, Recall@3 1.000, MRR 1.000, and nDCG@3 1.000 across six queries; mean latency was 320.29 ms, with zero request errors. The sample was 1 English, 3 Hindi, and 2 Marathi queries (five cross-language pairs to English, one English-to-English). Every label is marked unverified; there is no held-out or no-result query. Treat these numbers only as a tiny, unreviewed smoke test—not semantic accuracy or broad language coverage. Live evaluation must only be run with approved event API access.

## How it works
React (CDN) -> FastAPI -> embedding -> cosine similarity -> ranked schemes.

## Data and freshness
The six-record seed points to official scheme portals or guidelines through `source_url`; `last_verified` is a recorded check date, not a guarantee that a page or policy remains current. Existing scheme claims were not independently re-verified in this work, and no new records were added. Verify details on the linked official source before acting.

## Model calls
Only `backend/param2.py` calls Param 2: one call per uncached scheme and one per search. Scheme cache identity includes the configured endpoint, effective model ID, and exact embedded text. No dimension override is sent by this application. Mock mode uses character trigrams (not AI) and is only a plumbing check.

For retrieval, Param 2's model card recommends the instruction `Retrieve text based on user query.` for query embeddings and no instruction for document embeddings. The live adapter follows this distinction. A cosine similarity score is a ranking signal, not a probability or accuracy percentage.

Recall@k is the fraction of labeled relevant schemes retrieved in the first k positions; MRR is the reciprocal rank of the first relevant scheme; nDCG@3 discounts relevant schemes appearing lower in the top three. These are binary-label metrics in the current evaluator.

## Improving retrieval quality
- Keep the corpus accurate and focused: use official scheme titles, clear descriptions, eligibility, benefits and relevant application terms, each checked against the source.
- Evaluate with human-labeled queries and expected scheme IDs. Include cross-language and code-mixed queries; report Recall@3, MRR and nDCG@3 by language.
- Fix mislabeled or weak examples before changing ranking logic. Compare each change on the same labeled set and keep a separate holdout set for final reporting.
- Do not treat mock-mode scores as semantic-search results. Run live evaluation only with permitted event API access and report actual results and limitations.

## Before submitting
- [ ] Verify the live endpoint contract and confirm embedding caching is allowed
- [x] Replace sample records with official-source-linked scheme records and verification dates
- [ ] Review the six existing labels and build separate development and held-out sets
- [x] Add Recall@1, Recall@3, MRR, nDCG@3, latency, and grouped evaluation reporting
- [ ] Add dataset credits to the records
