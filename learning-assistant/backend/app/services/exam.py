"""Question bank, quiz generation (adaptive), grading, flashcards with spaced repetition."""
from __future__ import annotations

import random
import re
import uuid
from collections import Counter
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from .. import db
from ..content import questions_cn
from ..providers import ProviderError, llm
from . import knowledge, learner
from .retrieval import tokenize

DISCLAIMER = "Illustrative VTU-style format, not official previous-year questions."


# ------------------------------------------------------------------ bank
def _bank_cn() -> list[dict]:
    out = []
    for i, (tid, diff, q, opts, ans, expl, tag) in enumerate(questions_cn.MCQ, 1):
        out.append({"id": f"cn-m-{i:03d}", "subject_id": "cn", "topic_id": tid, "type": "mcq", "marks": 2, "difficulty": diff,
                    "question": q, "options": opts, "answer": ans, "explanation": expl, "error_tag": tag, "source": "curated"})
    for i, (tid, diff, marks, q, model, rubric) in enumerate(questions_cn.WRITTEN, 1):
        out.append({"id": f"cn-w-{i:03d}", "subject_id": "cn", "topic_id": tid, "type": "short" if marks <= 5 else "long",
                    "marks": marks, "difficulty": diff, "question": q, "model_answer": model,
                    "rubric": [{"concept": c, "keywords": k} for c, k in rubric], "explanation": model, "error_tag": None,
                    "source": "curated"})
    return out


_CN = None


def all_questions(subject_id: str) -> list[dict]:
    global _CN
    qs: list[dict] = []
    if subject_id == "cn":
        if _CN is None:
            _CN = _bank_cn()
        qs.extend(_CN)
    for r in db.q("SELECT payload, source FROM generated_questions WHERE subject_id=?", (subject_id,)):
        p = db.unj(r["payload"], None)
        if p:
            p["source"] = r["source"]
            qs.append(p)
    return qs


def question_by_id(subject_id: str, qid: str) -> dict | None:
    return next((q for q in all_questions(subject_id) if q["id"] == qid), None)


def public(q: dict) -> dict:
    keep = ("id", "subject_id", "topic_id", "type", "marks", "difficulty", "question", "options", "source")
    return {k: q[k] for k in keep if k in q}


def bank_stats(subject_id: str) -> dict:
    qs = all_questions(subject_id)
    return {"total": len(qs), "by_type": dict(Counter(q["type"] for q in qs)),
            "by_difficulty": dict(Counter(q["difficulty"] for q in qs)),
            "by_topic": dict(Counter(q["topic_id"] for q in qs)), "disclaimer": DISCLAIMER}


# ------------------------------------------------------------------ live generation (schema-validated)
class GenQuestion(BaseModel):
    type: Literal["mcq", "short", "long"]
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    question: str = Field(min_length=10, max_length=600)
    options: list[str] | None = None
    answer: int | None = None
    explanation: str = Field(min_length=5, max_length=1200)
    model_answer: str | None = None
    rubric: list[str] | None = None

    @field_validator("options")
    @classmethod
    def _opts(cls, v):
        if v is not None and not (3 <= len(v) <= 5):
            raise ValueError("MCQ needs 3-5 options")
        return v


class GenBatch(BaseModel):
    questions: list[GenQuestion] = Field(min_length=1, max_length=10)


def generate_live(subject_id: str, topic_id: str, n: int = 4) -> list[dict]:
    t = knowledge.topic(subject_id, topic_id)
    if not t:
        raise ValueError("Unknown topic")
    ctx = t["body"].get("explanation", "")
    if not llm.live:
        raise ProviderError("Question generation needs live AI mode")
    sys = "You write exam questions for a university course. Use only the supplied notes. Output JSON only."
    prompt = (f"Topic: {t['name']}\nNotes: {ctx}\nWrite {n} questions as JSON {{\"questions\":[{{\"type\":\"mcq|short|long\","
              "\"difficulty\":\"easy|medium|hard\",\"question\":str,\"options\":[str]|null,\"answer\":index|null,"
              "\"explanation\":str,\"model_answer\":str|null,\"rubric\":[str]|null}}]}}. Mix MCQ and short.")
    batch = llm.complete_json(sys, prompt, GenBatch)
    out = []
    for g in batch.questions:
        if g.type == "mcq" and (g.options is None or g.answer is None or not 0 <= g.answer < len(g.options)):
            continue
        if g.type != "mcq" and not g.rubric:
            continue
        qid = f"gen-{uuid.uuid4().hex[:8]}"
        q = {"id": qid, "subject_id": subject_id, "topic_id": topic_id, "type": g.type,
             "marks": 2 if g.type == "mcq" else 5 if g.type == "short" else 10, "difficulty": g.difficulty,
             "question": g.question, "explanation": g.explanation, "error_tag": None}
        if g.type == "mcq":
            q.update(options=g.options, answer=g.answer)
        else:
            q.update(model_answer=g.model_answer or g.explanation,
                     rubric=[{"concept": r, "keywords": [w for w in tokenize(r)][:4] or [r.lower()]} for r in g.rubric or []])
        db.x("INSERT INTO generated_questions(id,subject_id,topic_id,payload,source,created) VALUES(?,?,?,?,?,?)",
             (qid, subject_id, topic_id, db.j(q), "live-generated", db.now()))
        out.append(q)
    return out


# ------------------------------------------------------------------ offline auto questions for uploaded subjects
def ensure_auto_questions(subject_id: str) -> int:
    """Cloze MCQs and 'explain' short questions derived from uploaded chunks (offline, deterministic)."""
    if db.q1("SELECT 1 FROM subjects WHERE id=? AND builtin=1", (subject_id,)):
        return 0
    made = 0
    topics = knowledge.topics(subject_id)
    all_terms: list[str] = []
    per_topic: dict[str, list[str]] = {}
    for t in topics:
        chunks = db.q("SELECT text FROM chunks WHERE subject_id=? AND topic_id=?", (subject_id, t["id"]))
        tf = Counter(w for c in chunks for w in re.findall(r"[A-Za-z][A-Za-z\-]{4,}", c["text"]))
        terms = [w for w, _ in tf.most_common(12) if w.lower() not in {"which", "these", "their", "there", "would", "other"}]
        per_topic[t["id"]] = terms
        all_terms.extend(terms)
    rnd = random.Random(7)
    for t in topics:
        chunks = db.q("SELECT text FROM chunks WHERE subject_id=? AND topic_id=?", (subject_id, t["id"]))
        sents = [s.strip() for c in chunks for s in re.split(r"(?<=[.!?])\s+", c["text"]) if 60 <= len(s.strip()) <= 240]
        for si, s in enumerate(sents[:3]):
            qid = f"auto-{t['id']}-{si}"
            if db.q1("SELECT 1 FROM generated_questions WHERE id=?", (qid,)):
                continue
            term = next((w for w in per_topic[t["id"]] if re.search(rf"\b{re.escape(w)}\b", s)), None)
            if not term:
                continue
            pool = [w for w in dict.fromkeys(all_terms) if w.lower() != term.lower()]
            if len(pool) < 3:
                continue
            opts = rnd.sample(pool, 3) + [term]
            rnd.shuffle(opts)
            q = {"id": qid, "subject_id": subject_id, "topic_id": t["id"], "type": "mcq", "marks": 2, "difficulty": "medium",
                 "question": "Fill in the blank from your material: " + re.sub(rf"\b{re.escape(term)}\b", "_____", s, count=1),
                 "options": opts, "answer": opts.index(term), "explanation": f"From your material: \"{s}\"", "error_tag": "recall-gap"}
            db.x("INSERT INTO generated_questions(id,subject_id,topic_id,payload,source,created) VALUES(?,?,?,?,?,?)",
                 (qid, subject_id, t["id"], db.j(q), "auto-cloze (offline)", db.now()))
            made += 1
        qid = f"auto-{t['id']}-x"
        if not db.q1("SELECT 1 FROM generated_questions WHERE id=?", (qid,)) and per_topic[t["id"]]:
            kws = per_topic[t["id"]][:6]
            body = t["body"].get("explanation") or ""
            q = {"id": qid, "subject_id": subject_id, "topic_id": t["id"], "type": "short", "marks": 5, "difficulty": "medium",
                 "question": f"Explain '{t['name']}' as covered in your material.", "model_answer": body,
                 "rubric": [{"concept": k, "keywords": [k.lower()]} for k in kws[:4]], "explanation": body, "error_tag": None}
            db.x("INSERT INTO generated_questions(id,subject_id,topic_id,payload,source,created) VALUES(?,?,?,?,?,?)",
                 (qid, subject_id, t["id"], db.j(q), "auto-rubric (offline)", db.now()))
            made += 1
    return made


# ------------------------------------------------------------------ quiz generation
def generate_quiz(pid: str, sid: str, n: int = 8, topics: list[str] | None = None, difficulty: str | None = None,
                  types: list[str] | None = None, marks: list[int] | None = None, kind: str = "quiz",
                  timed_seconds: int | None = None, adaptive: bool = True, seed: int | None = None) -> dict:
    ensure_auto_questions(sid)
    pool = all_questions(sid)
    if topics:
        pool = [q for q in pool if q["topic_id"] in topics]
    if types:
        pool = [q for q in pool if q["type"] in types]
    if marks:
        pool = [q for q in pool if q["marks"] in marks]
    if difficulty and difficulty != "any":
        pool = [q for q in pool if q["difficulty"] == difficulty]
    if not pool:
        raise ValueError("No questions match these filters")
    mm = learner.mastery_map(pid, sid)
    rnd = random.Random(seed if seed is not None else random.randrange(1 << 30))
    seen = {r["qid"] for r in db.q("SELECT qid FROM attempts WHERE profile_id=? AND subject_id=? AND qid IS NOT NULL", (pid, sid))}

    def weight(q):
        m = mm.get(q["topic_id"], {"mastery": 0.3, "attempts": 0})
        w = (1 - m["mastery"]) + 0.15 if adaptive else 1.0
        if adaptive and not difficulty:
            tgt = "easy" if m["mastery"] < 0.4 else "medium" if m["mastery"] < 0.7 else "hard"
            w *= 1.6 if q["difficulty"] == tgt else 1.0 if q["difficulty"] == "medium" else 0.6
        if q["id"] in seen:
            w *= 0.5
        return max(w, 0.02)

    chosen: list[dict] = []
    cand = pool[:]
    while cand and len(chosen) < n:
        ws = [weight(q) for q in cand]
        pick = rnd.choices(range(len(cand)), weights=ws, k=1)[0]
        chosen.append(cand.pop(pick))
    qid = "q" + uuid.uuid4().hex[:10]
    if timed_seconds is None and kind == "test":
        timed_seconds = sum(60 if q["type"] == "mcq" else 240 if q["type"] == "short" else 480 for q in chosen)
    db.x("INSERT INTO quizzes(id,profile_id,subject_id,kind,questions,created,timed_seconds) VALUES(?,?,?,?,?,?,?)",
         (qid, pid, sid, kind, db.j([q["id"] for q in chosen]), db.now(), timed_seconds))
    return {"id": qid, "kind": kind, "timed_seconds": timed_seconds, "adaptive": adaptive,
            "questions": [public(q) for q in chosen], "disclaimer": DISCLAIMER,
            "total_marks": sum(q["marks"] for q in chosen)}


# ------------------------------------------------------------------ grading
class LLMGrade(BaseModel):
    score: float = Field(ge=0, le=1)
    feedback: str = Field(max_length=800)
    missed: list[str] = []


def grade_written_offline(q: dict, answer: str) -> dict:
    text = (answer or "").lower()
    matched, missed = [], []
    for item in q["rubric"]:
        if any(k.lower() in text for k in item["keywords"]):
            matched.append(item["concept"])
        else:
            missed.append(item["concept"])
    words = len(text.split())
    cov = len(matched) / len(q["rubric"]) if q["rubric"] else 0.0
    if words < 4:
        cov = 0.0
    fb = (f"Covered {len(matched)} of {len(q['rubric'])} rubric concepts." +
          (f" Missing: {'; '.join(missed)}." if missed else " Good coverage.") +
          (" Your answer is very short; add explanation and an example." if words < 15 and cov > 0 else ""))
    return {"score": round(cov, 3), "matched": matched, "missed": missed, "feedback": fb,
            "grader": "offline rubric keyword coverage (not an AI judgement)"}


def grade_written(q: dict, answer: str) -> dict:
    off = grade_written_offline(q, answer)
    if not llm.live or len((answer or "").strip()) < 4:
        return off
    try:
        rub = "; ".join(r["concept"] for r in q["rubric"])
        g = llm.complete_json("You are a strict but fair examiner. Grade only against the rubric. Output JSON {score:0-1, feedback, missed:[...]}",
                              f"Question: {q['question']}\nRubric concepts: {rub}\nStudent answer: {answer[:3000]}", LLMGrade)
        return {"score": round(g.score, 3), "matched": [c["concept"] for c in q["rubric"] if c["concept"] not in g.missed],
                "missed": g.missed, "feedback": g.feedback, "grader": f"live LLM ({llm.provider.name}) against rubric"}  # type: ignore[union-attr]
    except ProviderError as e:
        off["grader"] += f" (live grading failed: {e}; fell back to offline rubric)"
        return off


def grade_one(q: dict, answer) -> dict:
    if q["type"] == "mcq":
        try:
            sel = int(answer)
        except (TypeError, ValueError):
            sel = -1
        ok = sel == q["answer"]
        return {"qid": q["id"], "topic_id": q["topic_id"], "type": "mcq", "score": 1.0 if ok else 0.0, "correct": ok,
                "selected": sel, "correct_index": q["answer"], "correct_text": q["options"][q["answer"]],
                "explanation": q["explanation"], "error_tag": None if ok else q.get("error_tag"),
                "marks": q["marks"], "difficulty": q["difficulty"], "grader": "deterministic"}
    g = grade_written(q, str(answer or ""))
    return {"qid": q["id"], "topic_id": q["topic_id"], "type": q["type"], "score": g["score"], "correct": g["score"] >= 0.6,
            "feedback": g["feedback"], "matched": g["matched"], "missed": g["missed"], "model_answer": q["model_answer"],
            "marks": q["marks"], "awarded": round(g["score"] * q["marks"], 1), "difficulty": q["difficulty"],
            "error_tag": None if g["score"] >= 0.6 else (q.get("error_tag") or f"{q['topic_id']}-concept-gap"), "grader": g["grader"]}


def grade_answers(sid: str, answers: dict[str, object]) -> list[dict]:
    res = []
    for qid, ans in answers.items():
        q = question_by_id(sid, qid)
        if q:
            res.append(grade_one(q, ans))
    return res


# ------------------------------------------------------------------ flashcards (SM-2 style)
def build_deck(pid: str, sid: str, topics: list[str] | None = None, limit: int = 20) -> dict:
    mm = learner.mastery_map(pid, sid)
    tl = [t for t in knowledge.topics(sid) if not topics or t["id"] in topics]
    tl.sort(key=lambda t: mm[t["id"]]["mastery"])
    added = 0
    for t in tl:
        b = t["body"]
        cards = []
        for i, pt in enumerate((b.get("revision") or [])[:4]):
            cards.append((f"{t['name']}: recall key point #{i + 1}", pt))
        for ex in (b.get("exam") or [])[:2]:
            cards.append((ex, (b.get("explanation") or "")[:500]))
        for q in all_questions(sid):
            if q["topic_id"] == t["id"] and q["type"] == "mcq" and mm[t["id"]]["mastery"] < 0.7:
                cards.append((q["question"], f"{q['options'][q['answer']]} - {q['explanation']}"))
                break
        for f, bk in cards:
            if added >= limit:
                break
            try:
                db.x("INSERT INTO flashcards(profile_id,subject_id,topic_id,front,back,due) VALUES(?,?,?,?,?,?)",
                     (pid, sid, t["id"], f, bk, db.now()))
                added += 1
            except Exception:  # duplicate front: already in deck
                pass
    return {"added": added, **deck_stats(pid, sid)}


def deck_stats(pid: str, sid: str) -> dict:
    r = db.q1("SELECT COUNT(*) total, SUM(CASE WHEN due<=? THEN 1 ELSE 0 END) due FROM flashcards WHERE profile_id=? AND subject_id=?",
              (db.now(), pid, sid))
    return {"total": r["total"], "due": r["due"] or 0}


def due_cards(pid: str, sid: str, limit: int = 20) -> list[dict]:
    return db.q("SELECT id, topic_id, front, back, reps, interval, ease FROM flashcards WHERE profile_id=? AND subject_id=? AND due<=? "
                "ORDER BY due LIMIT ?", (pid, sid, db.now(), limit))


def review_card(pid: str, card_id: int, rating: int) -> dict:
    """rating: 0 again, 1 hard, 2 good, 3 easy. SM-2 variant with day intervals."""
    c = db.q1("SELECT * FROM flashcards WHERE id=? AND profile_id=?", (card_id, pid))
    if not c:
        raise KeyError("card")
    ease, reps, interval = c["ease"], c["reps"], c["interval"]
    if rating == 0:
        reps, interval, ease = 0, 0.0, max(1.3, ease - 0.2)
        due = db.now() + 600
    else:
        q = {1: 3, 2: 4, 3: 5}[rating]
        ease = max(1.3, ease + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)))
        reps += 1
        interval = 1.0 if reps == 1 else 3.0 if reps == 2 else round(interval * ease * (0.8 if rating == 1 else 1.3 if rating == 3 else 1.0), 1)
        due = db.now() + interval * 86400
    db.x("UPDATE flashcards SET ease=?, reps=?, interval=?, due=? WHERE id=?", (ease, reps, interval, due, card_id))
    learner.record_attempt(pid, c["subject_id"], c["topic_id"], {0: 0.0, 1: 0.5, 2: 0.85, 3: 1.0}[rating], "flashcard", None, "easy")
    db.x("INSERT INTO revision_log(profile_id,subject_id,topic_id,kind,ts) VALUES(?,?,?,?,?)",
         (pid, c["subject_id"], c["topic_id"], "flashcard", db.now()))
    return {"id": card_id, "ease": round(ease, 2), "interval_days": interval, "reps": reps}
