from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
load_dotenv(ROOT / ".env")
load_dotenv(BACKEND / ".env")
load_dotenv(ROOT.parent / ".env")  # optional suite-level .env shared with the Interview Coach

DATA_DIR = Path(os.getenv("SYNAPSE_DATA_DIR", ROOT / "data"))
UPLOAD_DIR = DATA_DIR / "uploads"
CHROMA_DIR = DATA_DIR / "chroma"
DB_PATH = Path(os.getenv("SYNAPSE_DB", DATA_DIR / "synapse.db"))
CACHE_DIR = Path(os.getenv("SYNAPSE_CACHE", ROOT / ".cache"))
HF_HOME = CACHE_DIR / "hf"
FRONTEND_DIST = ROOT / "frontend" / "dist"

# Make sentence-transformers cache inside the project (download once)
os.environ.setdefault("HF_HOME", str(HF_HOME))
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

API_PORT = int(os.getenv("SYNAPSE_API_PORT", "8102"))
UI_PORT = int(os.getenv("SYNAPSE_UI_PORT", "3102"))

MAX_UPLOAD_BYTES = int(os.getenv("SYNAPSE_MAX_UPLOAD_MB", "10")) * 1024 * 1024
ALLOWED_EXT = {".pdf", ".txt", ".md", ".docx"}
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DISABLE_EMBEDDINGS = os.getenv("SYNAPSE_DISABLE_EMBEDDINGS", "0") == "1"

CORS_ORIGINS = [f"http://localhost:{UI_PORT}", f"http://127.0.0.1:{UI_PORT}",
                f"http://localhost:{API_PORT}", f"http://127.0.0.1:{API_PORT}",
                "http://localhost:5173", "http://127.0.0.1:5173"]

for d in (DATA_DIR, UPLOAD_DIR, CHROMA_DIR, HF_HOME):
    d.mkdir(parents=True, exist_ok=True)
