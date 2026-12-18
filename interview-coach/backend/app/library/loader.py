"""Loads the Knowledge Library from backend/content/library/<area>/<topic>.md (front-matter + markdown).

Adding a topic = adding a markdown file; no code change needed. Content is cached by file mtime.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import frontmatter

CONTENT_DIR = Path(__file__).resolve().parents[2] / "content" / "library"
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")
AREA_META = {
    "dsa": ("Data Structures & Algorithms", 1), "os": ("Operating Systems", 2), "dbms": ("Databases", 3),
    "networks": ("Computer Networks", 4), "oop": ("Object-Oriented Design", 5),
    "system-design": ("System Design", 6), "behavioral": ("Behavioral & Communication", 7),
}
REQUIRED = ("title", "summary", "skills")
LIST_FIELDS = ("key", "slug", "title", "summary", "skills", "minutes")
_cache: dict[str, tuple[float, dict[str, Any]]] = {}


def _load_file(p: Path) -> dict[str, Any]:
    mt = p.stat().st_mtime
    hit = _cache.get(str(p))
    if hit and hit[0] == mt:
        return hit[1]
    post = frontmatter.load(p)
    m = post.metadata
    missing = [k for k in REQUIRED if k not in m]
    if missing:
        raise ValueError(f"{p.name}: missing front-matter {missing}")
    area = p.parent.name
    topic = {
        "key": f"{area}/{p.stem}", "area": area, "slug": p.stem, "title": str(m["title"]), "summary": str(m["summary"]),
        "order": int(m.get("order", 99)), "skills": list(m["skills"]), "related": list(m.get("related") or []),
        "self_check": [{"q": str(c["q"]), "a": str(c["a"])} for c in (m.get("self_check") or [])],
        "body": post.content.strip(),
        "minutes": max(1, round(len(post.content.split()) / 200)),
    }
    _cache[str(p)] = (mt, topic)
    return topic


def load_all() -> list[dict[str, Any]]:
    topics = []
    for p in sorted(CONTENT_DIR.glob("*/*.md")):
        if SLUG.match(p.parent.name) and SLUG.match(p.stem):
            topics.append(_load_file(p))
    topics.sort(key=lambda t: (AREA_META.get(t["area"], (t["area"], 99))[1], t["order"], t["title"]))
    return topics


def get_topic(area: str, slug: str) -> dict[str, Any] | None:
    # resolved only through the loaded index: user input never becomes a filesystem path
    return next((t for t in load_all() if t["area"] == area and t["slug"] == slug), None)


def _brief(t: dict[str, Any]) -> dict[str, Any]:
    return {k: t[k] for k in LIST_FIELDS} | {"checks": len(t["self_check"])}


def index() -> list[dict[str, Any]]:
    topics = load_all()
    out = []
    ordered = sorted(AREA_META.items(), key=lambda kv: kv[1][1])
    names = [(a, n) for a, (n, _) in ordered] + [(a, a.replace("-", " ").title()) for a in sorted({t["area"] for t in topics} - set(AREA_META))]
    for area, name in names:
        ts = [t for t in topics if t["area"] == area]
        if ts:
            out.append({"id": area, "name": name, "topics": [_brief(t) for t in ts]})
    return out


def search(q: str, limit: int = 20) -> list[dict[str, Any]]:
    terms = [w for w in re.findall(r"[a-z0-9+#]+", q.lower()) if len(w) > 1]
    if not terms:
        return []
    scored = []
    for t in load_all():
        title, summ, body = t["title"].lower(), t["summary"].lower(), t["body"].lower()
        s = 0.0
        for w in terms:
            s += 5 * title.count(w) + 2 * summ.count(w) + min(body.count(w), 6)
        if all(w in (title + " " + summ + " " + body) for w in terms):
            s *= 1.5
        if s > 0:
            idx = body.find(terms[0])
            snippet = t["body"][max(0, idx - 60): idx + 120].replace("\n", " ") if idx >= 0 else t["summary"]
            scored.append((s, {"key": t["key"], "area": t["area"], "title": t["title"], "summary": t["summary"], "snippet": snippet.strip()}))
    scored.sort(key=lambda x: -x[0])
    return [x[1] for x in scored[:limit]]
