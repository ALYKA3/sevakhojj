import os
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())


load_env()
MODE = os.getenv("PARAM2_MODE", "mock").strip().lower()
if MODE not in {"mock", "live"}:
    raise ValueError("PARAM2_MODE must be mock or live")
URL = os.getenv("PARAM2_URL", "")
MODEL = os.getenv("PARAM2_MODEL", "")
API_KEY = os.getenv("PARAM2_API_KEY", "")
DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg://sevakhoj:CHANGE_ME@localhost:5432/sevakhoj"
)
DATA = ROOT / "database" / "seed" / "services.json"
CACHE = ROOT / "database" / "embeddings" / f"{MODE}.json"

# Param 2's documented default output is 2,048 dimensions. The app does not
# request a truncated dimension, so a different live vector is a contract error.
EMBEDDING_DIMENSIONS = 2048
MOCK_EMBEDDING_DIMENSIONS = 256

try:
    MIN_SIMILARITY = float(os.getenv("SEARCH_MIN_SIMILARITY", "0.25"))
except ValueError as exc:
    raise ValueError("SEARCH_MIN_SIMILARITY must be a number between -1 and 1") from exc
if not math.isfinite(MIN_SIMILARITY) or not -1 <= MIN_SIMILARITY <= 1:
    raise ValueError("SEARCH_MIN_SIMILARITY must be a number between -1 and 1")
