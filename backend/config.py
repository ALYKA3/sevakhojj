import os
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
MODE = os.getenv("PARAM2_MODE", "mock")
URL = os.getenv("PARAM2_URL", "")
MODEL = os.getenv("PARAM2_MODEL", "")
API_KEY = os.getenv("PARAM2_API_KEY", "")
DATA = ROOT / "database" / "seed" / "services.json"
CACHE = ROOT / "database" / "embeddings" / f"{MODE}.json"
