import os
import math
import ssl
from pathlib import Path
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parent.parent


def load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                value = value.strip()
                if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
                    value = value[1:-1]
                os.environ.setdefault(key.strip(), value)


load_env()
MODE = os.getenv("PARAM2_MODE", "mock").strip().lower()
if MODE not in {"mock", "live"}:
    raise ValueError("PARAM2_MODE must be mock or live")
URL = os.getenv("PARAM2_URL", "")
MODEL = os.getenv("PARAM2_MODEL", "")
API_KEY = os.getenv("PARAM2_API_KEY", "")
DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql+pg8000://sevakhoj:CHANGE_ME@localhost:5432/sevakhoj"
).strip()
if len(DATABASE_URL) >= 2 and DATABASE_URL[0] == DATABASE_URL[-1] and DATABASE_URL[0] in {"'", '"'}:
    DATABASE_URL = DATABASE_URL[1:-1]
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+pg8000://", 1)
elif DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+pg8000://", 1)
elif DATABASE_URL.startswith("postgresql+psycopg://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql+psycopg://", "postgresql+pg8000://", 1)
DATABASE_CONNECT_ARGS = {}
_database_url = make_url(DATABASE_URL)
if _database_url.drivername == "postgresql+pg8000":
    _database_query = dict(_database_url.query)
    _sslmode = _database_query.pop("sslmode", None)
    # pg8000 does not implement libpq's channel_binding URL option; verified TLS
    # protects the hosted Neon connection independently.
    _database_query.pop("channel_binding", None)
    if _sslmode in {"require", "verify-ca", "verify-full"}:
        DATABASE_CONNECT_ARGS["ssl_context"] = ssl.create_default_context()
    DATABASE_URL = _database_url.set(query=_database_query).render_as_string(hide_password=False)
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
