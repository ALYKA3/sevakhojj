import logging
import time
from collections import defaultdict, deque

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles

from . import config, param2, search
from .schemas import SearchRequest, SearchResponse

app = FastAPI(title="SevaKhoj API")
hits = defaultdict(deque)


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": config.MODE}


@app.post("/api/search", response_model=SearchResponse)
def run_search(body: SearchRequest, request: Request):
    recent, now = hits[request.client.host], time.time()
    while recent and now - recent[0] > 60:
        recent.popleft()
    if len(recent) >= 30:
        raise HTTPException(429, "Too many searches. Wait a minute.")
    recent.append(now)
    try:
        results = search.search(body.query, body.state, body.category)
    except param2.EmbeddingError as e:
        logging.warning("Embedding failed: %s", e)
        raise HTTPException(502, "Search is unavailable right now. Try again.")
    except search.CatalogError as e:
        logging.error("Scheme catalog is invalid: %s", e)
        raise HTTPException(500, "Scheme data is temporarily unavailable.")
    return {"results": results, "total_results": len(results), "mode": config.MODE}


# Same origin as the API, so no CORS setup is needed.
app.mount("/", StaticFiles(directory=config.ROOT / "frontend", html=True))
