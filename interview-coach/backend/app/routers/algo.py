"""Algorithm Studio backend: catalog (skill + related practice problems) and light 'studied' evidence.
The step generators themselves run in the browser (frontend/src/modules/algo/algorithms/*.ts) and are unit-tested there."""
from __future__ import annotations
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..core.activity import emit_event, log_activity
from ..core.db import current_profile_id, get_db, one
from ..core.mastery import record_evidence
from ..core.taxonomy import skill_name
from ..coding import service as svc

router = APIRouter(prefix="/api/algo", tags=["algo"])

CATALOG = {
    "binary-search": ("Binary Search", "algo-binary-search", ["insert-slot", "rotated-find", "min-belt-capacity"]),
    "bubble-sort": ("Bubble Sort", "algo-sorting", ["merge-bookings", "max-meetings"]),
    "merge-sort": ("Merge Sort", "algo-sorting", ["merge-bookings", "merge-sorted-chains"]),
    "sliding-window": ("Sliding Window", "algo-sliding-window", ["best-k-window", "longest-few-kinds", "smallest-cover-window"]),
    "two-pointers": ("Two Pointers", "algo-two-pointers", ["ferry-pairs", "zero-sum-triples", "drop-nth-from-end"]),
    "stack": ("Stack Operations", "ds-stacks-queues", ["bracket-check", "warmer-wait", "postfix-eval"]),
    "bfs": ("Breadth-First Search", "ds-graphs", ["shortest-corridor", "layer-sweep", "island-count"]),
    "dfs": ("Depth-First Search", "ds-graphs", ["island-count", "bst-check", "tree-diameter"]),
    "dijkstra": ("Dijkstra's Shortest Path", "ds-graphs", ["signal-delay", "build-order"]),
}


class StudiedIn(BaseModel):
    algo_id: str = Field(max_length=40)
    steps_viewed: int = Field(0, ge=0, le=100000)
    total_steps: int = Field(0, ge=0, le=100000)


@router.get("/catalog")
def catalog():
    out = []
    for aid, (name, skill, probs) in CATALOG.items():
        rel = [svc.get_problem(p).summary() for p in probs if svc.get_problem(p)]
        out.append({"id": aid, "name": name, "skill_id": skill, "skill_name": skill_name(skill), "problems": rel})
    return out


@router.post("/studied")
def studied(body: StudiedIn, pid: str = Depends(current_profile_id)):
    """Light evidence (source 'self', weight 0.3): only counts when the learner stepped through most of a run.
    At most one evidence record per algorithm per day so replaying cannot inflate mastery."""
    if body.algo_id not in CATALOG:
        return {"recorded": False, "reason": "unknown algorithm"}
    name, skill, _ = CATALOG[body.algo_id]
    completed = body.total_steps > 0 and body.steps_viewed >= 0.8 * body.total_steps
    with get_db() as db:
        db.execute("INSERT INTO algo_studied(profile_id,algo_id,steps_viewed,completed) VALUES(?,?,?,?)", (pid, body.algo_id, body.steps_viewed, int(completed)))
        today = one(db, "SELECT COUNT(*) n FROM algo_studied WHERE profile_id=? AND algo_id=? AND completed=1 AND date(created_at)=date('now')", (pid, body.algo_id))["n"]
        if not completed or today > 1:
            return {"recorded": False, "reason": "needs a (new) run viewed to at least 80% of its steps" if not completed else "already counted today"}
        st = record_evidence(db, pid, skill, 0.55, 1, "self", None, {"algo": body.algo_id, "steps": body.steps_viewed})
        log_activity(db, pid, "algo", f"Studied {name}", {"algo": body.algo_id, "steps": body.steps_viewed}, minutes=3)
        emit_event(db, pid, "algo-" + body.algo_id, "Algorithm Studio", "done", "step_generator", f"Viewed {body.steps_viewed}/{body.total_steps} steps of {name}; recorded light 'self' evidence for {skill_name(skill)}", 1, "studied")
        return {"recorded": True, "skill_id": skill, "mastery": st.score, "note": "Self-study evidence has low weight (0.3); coding practice counts more."}
