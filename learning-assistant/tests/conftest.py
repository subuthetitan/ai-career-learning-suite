import os
import sys
import tempfile
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="synapse_test_")
os.environ["SYNAPSE_DATA_DIR"] = _tmp
os.environ["SYNAPSE_DISABLE_EMBEDDINGS"] = "1"
for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "OLLAMA_HOST", "OLLAMA_MODEL"):
    os.environ.pop(k, None)
os.environ["SYNAPSE_MODE"] = "offline"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "sample_materials" / "CN_Study_Notes_TCPIP_Subnetting_DNS_FTP.pdf"


@pytest.fixture(scope="session")
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def sample_pdf():
    if not SAMPLE.exists():
        import subprocess
        subprocess.check_call([sys.executable, str(ROOT / "scripts" / "make_sample.py")])
    return SAMPLE.read_bytes()


@pytest.fixture(scope="session", autouse=True)
def _boot(client):
    """Start the app lifespan (DB init, seeding) once for every test module."""
    yield
