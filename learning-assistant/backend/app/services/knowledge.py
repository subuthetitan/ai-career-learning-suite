"""Subjects, topics, built-in notes seeding, and topic derivation for uploaded subjects."""
from __future__ import annotations

import re
import uuid
from collections import Counter

from .. import db
from ..content.topics_cn import SUBJECT as CN, TOPICS as CN_TOPICS
from .retrieval import retriever, tokenize

CN_ID = CN["id"]


def seed_builtin() -> None:
    """Idempotent: subject, topics and chunked built-in notes."""
    db.x("INSERT OR IGNORE INTO subjects(id,name,code,builtin,created) VALUES(?,?,?,1,?)",
         (CN_ID, CN["name"], CN["code"], db.now()))
    with db.tx() as c:
        for pos, t in enumerate(CN_TOPICS):
            body = {k: t[k] for k in ("explanation", "example", "mistakes", "revision", "exam", "analogy")}
            c.execute("INSERT OR REPLACE INTO topics(subject_id,id,name,layer,prereqs,body,position) VALUES(?,?,?,?,?,?,?)",
                      (CN_ID, t["id"], t["name"], t["layer"], db.j(t["prereqs"]), db.j(body), pos))
            did = f"builtin:{t['id']}"
            parts = [("Explanation", t["explanation"]), ("Worked example", t["example"]),
                     ("Common mistakes", " ".join(t["mistakes"])), ("Quick revision", " ".join(t["revision"])),
                     ("Exam points", " ".join(t["exam"]))]
            for i, (h, txt) in enumerate(parts):
                c.execute("INSERT OR REPLACE INTO chunks(id,subject_id,doc_id,doc_name,page,idx,heading,topic_id,text,source) "
                          "VALUES(?,?,?,?,?,?,?,?,?,'builtin')",
                          (f"{did}:{i}", CN_ID, did, f"Built-in notes: {t['name']}", None, i, h, t["id"], f"{t['name']} - {h}: {txt}"))
    retriever.invalidate()


def list_subjects() -> list[dict]:
    rows = db.q("SELECT * FROM subjects ORDER BY builtin DESC, created")
    for r in rows:
        r["topic_count"] = db.q1("SELECT COUNT(*) c FROM topics WHERE subject_id=?", (r["id"],))["c"]
        r["document_count"] = db.q1("SELECT COUNT(*) c FROM documents WHERE subject_id=?", (r["id"],))["c"]
    return rows


def create_subject(name: str, code: str | None) -> dict:
    sid = "s" + uuid.uuid4().hex[:8]
    db.x("INSERT INTO subjects(id,name,code,builtin,created) VALUES(?,?,?,0,?)", (sid, name.strip(), code, db.now()))
    return db.q1("SELECT * FROM subjects WHERE id=?", (sid,))


def delete_subject(sid: str) -> None:
    s = db.q1("SELECT * FROM subjects WHERE id=?", (sid,))
    if not s or s["builtin"]:
        raise ValueError("Built-in subjects cannot be deleted")
    for d in db.q("SELECT id FROM documents WHERE subject_id=?", (sid,)):
        retriever.delete_doc(d["id"])
    for t in ("chunks", "documents", "topics", "attempts", "confidence", "study_log", "quizzes", "flashcards",
              "plan_sessions", "qa_history", "revision_log", "generated_questions"):
        db.x(f"DELETE FROM {t} WHERE subject_id=?", (sid,))
    db.x("DELETE FROM subjects WHERE id=?", (sid,))
    retriever.invalidate()


def topics(subject_id: str) -> list[dict]:
    out = []
    for r in db.q("SELECT * FROM topics WHERE subject_id=? ORDER BY position", (subject_id,)):
        r["prereqs"] = db.unj(r["prereqs"], [])
        r["body"] = db.unj(r["body"], {})
        out.append(r)
    return out


def topic(subject_id: str, tid: str) -> dict | None:
    for t in topics(subject_id):
        if t["id"] == tid:
            return t
    return None


def topic_ids(subject_id: str) -> list[str]:
    return [r["id"] for r in db.q("SELECT id FROM topics WHERE subject_id=? ORDER BY position", (subject_id,))]


def prereq_closure(subject_id: str, tid: str) -> list[str]:
    by = {t["id"]: t for t in topics(subject_id)}
    seen: list[str] = []

    def walk(x: str):
        for p in by.get(x, {}).get("prereqs", []):
            if p in by and p not in seen:
                walk(p)
                seen.append(p)
    walk(tid)
    return seen


def topological_order(subject_id: str) -> list[str]:
    ts = topics(subject_id)
    by = {t["id"]: t for t in ts}
    out: list[str] = []
    state: dict[str, int] = {}

    def visit(x):
        if state.get(x):
            return
        state[x] = 1
        for p in by[x]["prereqs"]:
            if p in by:
                visit(p)
        out.append(x)
    for t in ts:
        visit(t["id"])
    return out


def upsert_topic(subject_id: str, tid: str | None, name: str, layer: str | None, prereqs: list[str], body: dict | None = None) -> dict:
    ids = set(topic_ids(subject_id))
    tid = tid or re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "topic-" + uuid.uuid4().hex[:4]
    prereqs = [p for p in prereqs if p in ids and p != tid]
    existing = db.q1("SELECT * FROM topics WHERE subject_id=? AND id=?", (subject_id, tid))
    if existing:
        merged = db.unj(existing["body"], {}) | (body or {})
        db.x("UPDATE topics SET name=?, layer=?, prereqs=?, body=? WHERE subject_id=? AND id=?",
             (name, layer, db.j(prereqs), db.j(merged), subject_id, tid))
    else:
        pos = db.q1("SELECT COALESCE(MAX(position),-1)+1 p FROM topics WHERE subject_id=?", (subject_id,))["p"]
        db.x("INSERT INTO topics(subject_id,id,name,layer,prereqs,body,position) VALUES(?,?,?,?,?,?,?)",
             (subject_id, tid, name, layer, db.j(prereqs), db.j(body or {}), pos))
    return topic(subject_id, tid)  # type: ignore[return-value]


def delete_topic(subject_id: str, tid: str) -> None:
    s = db.q1("SELECT builtin FROM subjects WHERE id=?", (subject_id,))
    if s and s["builtin"]:
        raise ValueError("Built-in topics are fixed")
    db.x("DELETE FROM topics WHERE subject_id=? AND id=?", (subject_id, tid))
    for t in topics(subject_id):
        if tid in t["prereqs"]:
            db.x("UPDATE topics SET prereqs=? WHERE subject_id=? AND id=?",
                 (db.j([p for p in t["prereqs"] if p != tid]), subject_id, t["id"]))


# ------------------------------------------------------------------ derive topics from uploaded material
def _cos(a: Counter, b: Counter) -> float:
    num = sum(a[t] * b.get(t, 0) for t in a)
    den = (sum(v * v for v in a.values()) ** 0.5) * (sum(v * v for v in b.values()) ** 0.5)
    return num / den if den else 0.0


def derive_topics(subject_id: str) -> list[dict]:
    """Group chunks of user documents into topics: by heading when headings exist, otherwise by greedy
    similarity clustering of consecutive chunks (term-frequency cosine). Topics are chained as prerequisites
    in document order. Existing manual topics are kept; chunks are linked to the nearest topic."""
    chunks = db.q("SELECT * FROM chunks WHERE subject_id=? AND source='user' ORDER BY doc_id, idx", (subject_id,))
    if not chunks:
        return topics(subject_id)
    groups: list[list[dict]] = []
    heads = {c["heading"] for c in chunks if c["heading"]}
    if len(heads) >= 3:
        for c in chunks:
            key = c["heading"] or (groups[-1][0]["heading"] if groups else "Introduction")
            if groups and (groups[-1][0]["heading"] or "Introduction") == key and groups[-1][0]["doc_id"] == c["doc_id"]:
                groups[-1].append(c)
            else:
                groups.append([c])
    else:
        cur: list[dict] = []
        cur_tf: Counter = Counter()
        for c in chunks:
            tf = Counter(tokenize(c["text"]))
            if cur and (_cos(cur_tf, tf) < 0.12 and len(cur) >= 2 or len(cur) >= 6):
                groups.append(cur)
                cur, cur_tf = [], Counter()
            cur.append(c)
            cur_tf.update(tf)
        if cur:
            groups.append(cur)
    # merge tiny trailing groups
    merged: list[list[dict]] = []
    for g in groups:
        if merged and len(heads) < 3 and len(g) == 1 and len(g[0]["text"]) < 200:
            merged[-1].extend(g)
        else:
            merged.append(g)
    existing = {t["name"].lower(): t for t in topics(subject_id)}
    prev_id = None
    out_ids = []
    for g in merged[:40]:
        head = g[0]["heading"]
        if head:
            name = head.strip()[:60]
        else:
            tf = Counter(w for c in g for w in tokenize(c["text"]))
            name = " ".join(w.capitalize() for w, _ in tf.most_common(3)) or "Topic"
        if name.lower() in existing:
            t = existing[name.lower()]
        else:
            body = {"explanation": " ".join(c["text"] for c in g[:2])[:900],
                    "revision": [s.strip() for c in g for s in re.split(r"(?<=[.!?])\s+", c["text"])[:1] if len(s) > 30][:5]}
            t = upsert_topic(subject_id, None, name, "Uploaded material", [prev_id] if prev_id else [], body)
        for c in g:
            db.x("UPDATE chunks SET topic_id=? WHERE id=?", (t["id"], c["id"]))
        prev_id = t["id"]
        out_ids.append(t["id"])
    retriever.invalidate()
    return topics(subject_id)
