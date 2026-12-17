# SevaKhoj
Multilingual government-scheme search (BharatGen Embeddathon 2026).

**Status:** prototype. The seed includes six nationally available schemes with official source links. Live Param 2 calls require `PARAM2_API_KEY` in `.env`; the endpoint and model are preconfigured.

Search works across English and Param 2 Embedding's 22 supported Indian languages. Users can select a summary language; non-English summaries are machine-translated drafts that need fluent-speaker review. Eligibility and application details remain in English and should be checked against the official source.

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
    .\.venv\Scripts\python.exe -m evaluation.run_evaluation

## How it works
React (CDN) -> FastAPI -> embedding -> cosine similarity -> ranked schemes.

## Model calls
Only `backend/param2.py`: one call per new or changed scheme (cached) and one per search.
Mock mode uses character trigrams (not AI). Remove it before submission.

For retrieval, Param 2's model card recommends the instruction `Retrieve text based on user query.` for query embeddings and no instruction for document embeddings. The live adapter follows this distinction. Scheme vectors are cached by model and text. A cosine similarity score is a ranking signal, not a probability or accuracy percentage.

## Improving retrieval quality
- Keep the corpus accurate and focused: use official scheme titles, clear descriptions, eligibility, benefits and relevant application terms, each checked against the source.
- Evaluate with human-labeled queries and expected scheme IDs. Include cross-language and code-mixed queries; report Recall@3, MRR and nDCG@3 by language.
- Fix mislabeled or weak examples before changing ranking logic. Compare each change on the same labeled set and keep a separate holdout set for final reporting.
- Do not treat mock-mode scores as semantic-search results. Run live evaluation only with permitted event API access and report actual results and limitations.

## Before submitting
- [ ] Verify the live endpoint contract and confirm embedding caching is allowed
- [x] Replace sample records with official-source-linked scheme records and verification dates
- [ ] Label more queries, with a separate test set; add Precision@K, nDCG, latency
- [ ] Record dataset credits, real results and limitations here
