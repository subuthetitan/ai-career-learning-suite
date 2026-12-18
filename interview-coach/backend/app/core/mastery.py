"""Evidence-weighted mastery model.

Each evidence item i has outcome o_i in [0,1] and weight
    w_i = source_w(source) * (0.6 + 0.2*difficulty) * 0.5**(age_days/HALF_LIFE)
(recency decay; HALF_LIFE = 30 days).
    S = sum(w_i*o_i)   W = sum(w_i)
    mastery    = S / (W + K)        K = 2.5 prior pseudo-weight pulling toward 0 ("unproven")
    confidence = W / (W + K)
So two correct answers (W~1.6) give mastery ~0.39, confidence ~0.39: never "mastered".
Other tracked stats: attempts, correct (outcome>=0.6), recent_rate (last 5 outcomes),
last_practiced, max difficulty attempted, recurring error tags (counts).
"""
from __future__ import annotations
import json
from datetime import datetime, timezone
from dataclasses import dataclass, asdict
from .taxonomy import valid_skill

HALF_LIFE = 30.0
K = 2.5
SOURCE_W = {"interview": 1.0, "coding": 1.2, "design": 1.0, "quiz": 0.5, "self": 0.3}


@dataclass
class MasteryState:
    skill_id: str
    score: float = 0.0
    confidence: float = 0.0
    attempts: int = 0
    correct: float = 0
    recent_rate: float = 0.0
    last_practiced: str | None = None
    max_difficulty: int = 0
    error_tags: dict | None = None
    evidence_weight: float = 0.0

    def dict(self):
        return asdict(self)


def _parse(ts: str) -> datetime:
    try:
        d = datetime.fromisoformat(ts.replace("Z", ""))
    except Exception:
        d = datetime.now(timezone.utc)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def compute_state(skill_id: str, items: list[dict], now: datetime | None = None) -> MasteryState:
    """Pure function: items = evidence rows (outcome, difficulty, source, error_tag, created_at)."""
    now = now or datetime.now(timezone.utc)
    S = W = 0.0
    tags: dict[str, int] = {}
    items = sorted(items, key=lambda r: r["created_at"])
    for r in items:
        age = max(0.0, (now - _parse(r["created_at"])).total_seconds() / 86400)
        w = SOURCE_W.get(r["source"], 0.5) * (0.6 + 0.2 * int(r["difficulty"] or 1)) * 0.5 ** (age / HALF_LIFE)
        S += w * r["outcome"]
        W += w
        if r.get("error_tag"):
            tags[r["error_tag"]] = tags.get(r["error_tag"], 0) + 1
    recent = [r["outcome"] for r in items[-5:]]
    return MasteryState(
        skill_id=skill_id, score=round(S / (W + K), 4), confidence=round(W / (W + K), 4),
        attempts=len(items), correct=sum(1 for r in items if r["outcome"] >= 0.6),
        recent_rate=round(sum(recent) / len(recent), 3) if recent else 0.0,
        last_practiced=items[-1]["created_at"] if items else None,
        max_difficulty=max((int(r["difficulty"] or 1) for r in items), default=0),
        error_tags=tags, evidence_weight=round(W, 3))


def record_evidence(db, profile_id: str, skill_id: str, outcome: float, difficulty: int = 1,
                    source: str = "interview", error_tag: str | None = None, meta: dict | None = None,
                    at: str | None = None, is_demo: int = 0) -> MasteryState:
    if not valid_skill(skill_id):
        raise ValueError(f"unknown skill id {skill_id}")
    outcome = min(1.0, max(0.0, float(outcome)))
    difficulty = min(3, max(1, int(difficulty)))
    if at:
        db.execute("INSERT INTO evidence(profile_id,skill_id,outcome,difficulty,source,error_tag,meta,created_at,is_demo) VALUES(?,?,?,?,?,?,?,?,?)",
                   (profile_id, skill_id, outcome, difficulty, source, error_tag, json.dumps(meta or {}), at, is_demo))
    else:
        db.execute("INSERT INTO evidence(profile_id,skill_id,outcome,difficulty,source,error_tag,meta,is_demo) VALUES(?,?,?,?,?,?,?,?)",
                   (profile_id, skill_id, outcome, difficulty, source, error_tag, json.dumps(meta or {}), is_demo))
    return _refresh(db, profile_id, skill_id, is_demo)


def _refresh(db, profile_id, skill_id, is_demo=0) -> MasteryState:
    rows = [dict(r) for r in db.execute(
        "SELECT outcome,difficulty,source,error_tag,created_at FROM evidence WHERE profile_id=? AND skill_id=? ORDER BY created_at DESC LIMIT 300",
        (profile_id, skill_id))]
    st = compute_state(skill_id, rows)
    db.execute("""INSERT INTO mastery(profile_id,skill_id,score,confidence,attempts,correct,recent_rate,last_practiced,max_difficulty,error_tags,evidence_weight,is_demo)
      VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(profile_id,skill_id) DO UPDATE SET score=excluded.score,confidence=excluded.confidence,
      attempts=excluded.attempts,correct=excluded.correct,recent_rate=excluded.recent_rate,last_practiced=excluded.last_practiced,
      max_difficulty=excluded.max_difficulty,error_tags=excluded.error_tags,evidence_weight=excluded.evidence_weight""",
               (profile_id, skill_id, st.score, st.confidence, st.attempts, st.correct, st.recent_rate, st.last_practiced,
                st.max_difficulty, json.dumps(st.error_tags), st.evidence_weight, is_demo))
    return st


def get_mastery(db, profile_id: str, decayed: bool = True) -> dict[str, MasteryState]:
    """All skills (untouched skills have zeroed state). Recomputed with decay at read time."""
    out = {}
    from .taxonomy import SKILL_IDS
    ev: dict[str, list] = {}
    for r in db.execute("SELECT skill_id,outcome,difficulty,source,error_tag,created_at FROM evidence WHERE profile_id=?", (profile_id,)):
        ev.setdefault(r["skill_id"], []).append(dict(r))
    for s in SKILL_IDS:
        out[s] = compute_state(s, ev.get(s, []))
    return out
