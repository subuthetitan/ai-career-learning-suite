"""FORGE Interview Coach API. Routers in app/routers/*.py exposing `router` are auto-mounted."""
from __future__ import annotations
import importlib, pkgutil, logging
from pathlib import Path
import os


def _load_env_files() -> None:
    """Tiny .env loader (no extra dependency): reads <project>/.env, backend/.env and the suite-level ../.env without overriding real env vars."""
    here = Path(__file__).resolve()
    for f in (here.parents[2] / ".env", here.parents[1] / ".env", here.parents[3] / ".env"):
        try:
            for line in f.read_text(encoding="utf-8-sig").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k, v = k.strip(), v.split(" #")[0].strip().strip('"').strip("'")
                if k and v and k not in os.environ:
                    os.environ[k] = v
        except OSError:
            pass


_load_env_files()
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .core import db as dbm, llm

log = logging.getLogger("forge")
app = FastAPI(title="FORGE Interview Coach", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
                   allow_methods=["*"], allow_headers=["*"], expose_headers=["Content-Disposition"])


@app.on_event("startup")
def _startup():
    dbm.init_db()
    from .core.demo import seed_demo
    with dbm.get_db() as db:
        seed_demo(db)


@app.get("/api/health")
def health():
    s = llm.status()
    return {"status": "ok", "mode": s["mode"], "provider": s["provider"], "last_error": s["last_error"], "app": "forge-interview-coach"}


MOUNT_ERRORS: dict[str, str] = {}


def _mount_routers():
    import app.routers as pkg
    for m in pkgutil.iter_modules(pkg.__path__):
        try:
            mod = importlib.import_module(f"app.routers.{m.name}")
            r = getattr(mod, "router", None)
            if r is not None:
                app.include_router(r)
        except Exception as e:  # a broken module must not take the whole API down
            MOUNT_ERRORS[m.name] = repr(e)
            log.exception("router %s failed to mount", m.name)


_mount_routers()


@app.get("/api/health/routers")
def router_health():
    return {"mount_errors": MOUNT_ERRORS}


DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        if path.startswith("api/"):
            from fastapi import HTTPException
            raise HTTPException(404)
        f = (DIST / path).resolve()
        if path and f.is_file() and DIST in f.parents:
            return FileResponse(f)
        return FileResponse(DIST / "index.html")
