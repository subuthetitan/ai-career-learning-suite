from __future__ import annotations

import json
import time
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from ..core import llm
from ..core.activity import emit_event, log_activity
from ..core.db import current_profile_id, get_db, jl, one, rows
from ..core.mastery import record_evidence
from ..design.evaluator import evaluate_design
from ..design.scenarios import COMPONENT_TYPES, SCENARIOS, get_scenario, scenario_public

router = APIRouter(prefix="/api/design", tags=["design"])

MAX_NODES, MAX_EDGES, MAX_TEXT = 60, 150, 4000


# ----------------------------------------------------------------- schemas ---
class NodeIn(BaseModel):
    id: str = Field(min_length=1, max_length=40)
    type: str
    label: str = Field("", max_length=60)
    x: float = 0
    y: float = 0
    config: dict[str, Any] = {}

    @field_validator("type")
    @classmethod
    def _type(cls, v: str) -> str:
        if v not in COMPONENT_TYPES:
            raise ValueError(f"unknown component type '{v}'")
        return v

    @field_validator("config")
    @classmethod
    def _cfg(cls, v: dict[str, Any]) -> dict[str, Any]:
        if len(json.dumps(v)) > 2000:
            raise ValueError("config too large")
        return v


class EdgeIn(BaseModel):
    source: str = Field(max_length=40)
    target: str = Field(max_length=40)
    label: str = Field("", max_length=60)


class GraphIn(BaseModel):
    nodes: list[NodeIn] = Field(default_factory=list, max_length=MAX_NODES)
    edges: list[EdgeIn] = Field(default_factory=list, max_length=MAX_EDGES)


class SaveIn(BaseModel):
    id: str | None = None
    name: str = Field(min_length=1, max_length=80)
    scenario_id: str | None = None
    graph: GraphIn
    rationale: str = Field("", max_length=MAX_TEXT)


class EvalIn(BaseModel):
    scenario_id: str
    graph: GraphIn
    rationale: str = Field("", max_length=MAX_TEXT)
    design_id: str | None = None


class AIFeedback(BaseModel):
    summary: str = Field(max_length=1200)
    reasoning_strengths: list[str] = Field(default_factory=list, max_length=5)
    reasoning_gaps: list[str] = Field(default_factory=list, max_length=5)
    interviewer_questions: list[str] = Field(default_factory=list, max_length=5)


# ------------------------------------------------------------------ routes ---
@router.get("/components")
def components():
    return [{"type": k, **v} for k, v in COMPONENT_TYPES.items()]


@router.get("/scenarios")
def scenarios():
    return [{"id": s["id"], "title": s["title"], "summary": s["summary"], "difficulty": s["difficulty"], "tier": s["tier"],
             "peak_qps": scenario_public(s)["estimates"]["peak_qps"]} for s in SCENARIOS]


@router.get("/scenarios/{scenario_id}")
def scenario(scenario_id: str):
    s = get_scenario(scenario_id)
    if not s:
        raise HTTPException(404, "Unknown scenario")
    return scenario_public(s)


@router.get("/scenarios/{scenario_id}/reference")
def reference(scenario_id: str):
    s = get_scenario(scenario_id)
    if not s:
        raise HTTPException(404, "Unknown scenario")
    return s["reference"]


def _row_out(r: dict, full: bool = True) -> dict:
    out = {"id": r["id"], "name": r["name"], "scenario_id": r["scenario_id"], "updated_at": r["updated_at"],
           "is_demo": r["is_demo"], "score": (jl(r.get("last_eval"), {}) or {}).get("overall")}
    if full:
        out.update(graph=jl(r["graph"], {}), rationale=r["rationale"], last_eval=jl(r.get("last_eval"), None))
    return out


@router.get("/designs")
def list_designs(pid: str = Depends(current_profile_id)):
    with get_db() as db:
        return [_row_out(r, full=False) for r in rows(db, "SELECT * FROM design_designs WHERE profile_id=? ORDER BY updated_at DESC", (pid,))]


@router.get("/designs/{design_id}")
def get_design(design_id: str, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        r = one(db, "SELECT * FROM design_designs WHERE id=? AND profile_id=?", (design_id, pid))
    if not r:
        raise HTTPException(404, "Design not found")
    return _row_out(r)


def _save(db, pid: str, body: SaveIn) -> str:
    if body.scenario_id and not get_scenario(body.scenario_id):
        raise HTTPException(422, "Unknown scenario")
    graph = body.graph.model_dump_json()
    if body.id:
        cur = db.execute("UPDATE design_designs SET name=?,scenario_id=?,graph=?,rationale=?,updated_at=datetime('now') WHERE id=? AND profile_id=?",
                         (body.name, body.scenario_id, graph, body.rationale, body.id, pid))
        if cur.rowcount:
            return body.id
    did = "d_" + uuid.uuid4().hex[:10]
    db.execute("INSERT INTO design_designs(id,profile_id,scenario_id,name,graph,rationale) VALUES(?,?,?,?,?,?)",
               (did, pid, body.scenario_id, body.name, graph, body.rationale))
    return did


@router.post("/designs")
def save_design(body: SaveIn, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        did = _save(db, pid, body)
        return _row_out(one(db, "SELECT * FROM design_designs WHERE id=?", (did,)), full=False)


@router.delete("/designs/{design_id}")
def delete_design(design_id: str, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        cur = db.execute("DELETE FROM design_designs WHERE id=? AND profile_id=?", (design_id, pid))
    if not cur.rowcount:
        raise HTTPException(404, "Design not found")
    return {"deleted": design_id}


def offline_feedback(scenario: dict, ev: dict, rationale: str) -> dict[str, Any]:
    """Deterministic written feedback built from the check results. Clearly labelled; not an LLM judgement."""
    f = ev["findings"]
    crit = [x for x in f if x["severity"] == "critical"]
    major = [x for x in f if x["severity"] == "major"]
    if not ev["dimensions"] or ev["overall"] == 0:
        summary = "The canvas is empty, so there is nothing to assess yet. Start from the client and trace one request to the data it needs."
    elif crit:
        summary = f"{len(crit)} critical issue(s) block this design from working at all: " + "; ".join(c["message"] for c in crit[:2])
    elif major:
        summary = f"The core path works. The main gaps for a {scenario['tier']}-scale system ({scenario['title']}) are: " + "; ".join(m["message"] for m in major[:3])
    else:
        summary = "No critical or major structural gaps were detected by the automated checks. Spend your remaining effort on explaining trade-offs and failure scenarios."
    gaps = [c["message"] for c in (crit + major)[:5]]
    return {
        "mode": "offline", "label": "Offline / simulated: written from deterministic check results, not by an AI model.",
        "summary": summary, "reasoning_strengths": ev["strengths"][:4], "reasoning_gaps": gaps,
        "interviewer_questions": ev["followup_questions"][:5],
    }


def ai_feedback(scenario: dict, graph: GraphIn, ev: dict, rationale: str) -> dict[str, Any]:
    fallback = offline_feedback(scenario, ev, rationale)
    if not llm.is_live():
        return fallback
    nodes = [f"{n.label or n.type} ({n.type}, {json.dumps(n.config)[:120]})" for n in graph.nodes]
    edges = {n.id: (n.label or n.type) for n in graph.nodes}
    edge_txt = [f"{edges.get(e.source, e.source)} -> {edges.get(e.target, e.target)}" + (f" [{e.label}]" if e.label else "") for e in graph.edges]
    system = ("You are a senior engineer interviewing a student on system design. Judge the quality of REASONING and fit to the "
              "scenario's scale, not the number of components. Be concise and concrete. Do not invent facts about the design. "
              "Return JSON with keys summary, reasoning_strengths, reasoning_gaps, interviewer_questions.")
    user = json.dumps({"scenario": scenario["title"], "requirements": scenario["functional"] + scenario["non_functional"],
                       "peak_qps": ev["estimates"]["peak_qps"], "components": nodes, "connections": edge_txt,
                       "student_rationale": rationale[:2000],
                       "automated_findings": [f["message"] for f in ev["findings"][:8]]})
    out = llm.complete_json(AIFeedback, system, user)
    if out is None:
        fb = dict(fallback)
        fb["label"] = "Live AI call failed; showing offline/simulated feedback instead. " + str(llm.status().get("last_error") or "")
        return fb
    return {"mode": "live", "label": f"AI feedback ({llm.provider()}); subjective, unlike the deterministic scores above.", **out.model_dump()}


@router.post("/evaluate")
def evaluate(body: EvalIn, pid: str = Depends(current_profile_id)):
    scenario = get_scenario(body.scenario_id)
    if not scenario:
        raise HTTPException(404, "Unknown scenario")
    run = "design-" + uuid.uuid4().hex[:8]
    graph = body.graph.model_dump()
    with get_db() as db:
        t0 = time.perf_counter()
        emit_event(db, pid, run, "Design Evaluator", "started", "load_scenario", f"Loaded scenario '{scenario['title']}' (tier {scenario['tier']})", 1, "ok")
        ev = evaluate_design(scenario, graph, body.rationale)
        ms = int((time.perf_counter() - t0) * 1000)
        emit_event(db, pid, run, "Design Evaluator", "done", "deterministic_checks",
                   f"Ran {ev['checks_run']} graph checks on {len(graph['nodes'])} components: {len(ev['findings'])} finding(s), score {ev['overall']}/100",
                   ms, f"{ev['overall']}")
        t1 = time.perf_counter()
        fb = ai_feedback(scenario, body.graph, ev, body.rationale)
        emit_event(db, pid, run, "Design Reviewer", "done" if fb["mode"] == "live" else "skipped", "llm.complete_json" if fb["mode"] == "live" else "offline_template",
                   "AI qualitative feedback generated" if fb["mode"] == "live" else "Offline mode or AI unavailable: deterministic written feedback used",
                   int((time.perf_counter() - t1) * 1000), fb["mode"])
        ev["ai_feedback"] = fb
        # evidence: only for a design that actually has components; score maps 0..100 -> 0..1
        if graph["nodes"]:
            top = next((f["check_id"] for f in ev["findings"]), None)
            st = record_evidence(db, pid, "system-design", ev["overall"] / 100.0, scenario["difficulty"], "design",
                                 error_tag=top, meta={"scenario": scenario["id"], "overall": ev["overall"]})
            ev["mastery"] = {"skill_id": "system-design", "score": round(st.score, 3), "confidence": round(st.confidence, 3)}
            emit_event(db, pid, run, "Mastery Updater", "done", "record_evidence", f"system-design mastery now {st.score:.2f} (design evidence)", 2, "updated")
            log_activity(db, pid, "design", f"Design evaluated: {scenario['title']} ({ev['overall']}/100)",
                         {"scenario": scenario["id"], "score": ev["overall"]}, minutes=10)
        ev["run_id"] = run
        if body.design_id:
            db.execute("UPDATE design_designs SET last_eval=?, graph=?, rationale=?, updated_at=datetime('now') WHERE id=? AND profile_id=?",
                       (json.dumps(ev), json.dumps(graph), body.rationale, body.design_id, pid))
    return ev
