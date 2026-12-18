"""Answer evaluation.

OFFLINE (rubric/keyword-based, deterministic, labelled as such): concept-group coverage + lexical heuristics.
It is weaker than an LLM judge: it cannot verify reasoning, only that expected concepts are mentioned.
LIVE: an LLM returns qualitative feedback; the final score blends rubric (50%) and LLM (50%), both reported separately and labelled
'subjective AI judgement'. Test results for code are NEVER produced here.
"""
from __future__ import annotations
import re
from pydantic import BaseModel, Field
from ..core import llm

DIMENSIONS = ["technical_correctness", "completeness", "conceptual_understanding", "problem_solving",
              "clarity", "edge_cases", "trade_offs", "structure", "relevance"]
WEIGHTS = {"technical_correctness": .24, "completeness": .18, "conceptual_understanding": .14, "problem_solving": .10,
           "clarity": .08, "edge_cases": .08, "trade_offs": .06, "structure": .06, "relevance": .06}
STAR_DIMS = ["situation", "task", "action", "result", "specificity", "reflection"]
STAR_W = {"situation": .12, "task": .10, "action": .28, "result": .22, "specificity": .14, "reflection": .14}

REASON = ["because", "so that", "which means", "therefore", "hence", "this ensures", "as a result", "since", "in order to"]
STRUCT = ["first", "second", "third", "then", "finally", "next", "step", "1.", "2.", "- ", "also", "additionally"]
TRADE = ["trade-off", "tradeoff", "versus", " vs ", "advantage", "disadvantage", "pros", "cons", "whereas", "however", "instead of", "downside", "at the cost", "compared to", "but "]
EDGE = ["edge case", "corner case", "empty", "null", "overflow", "worst case", "worst-case", "fail", "duplicate", "boundary", "concurrent", "if not", "otherwise", "except", "limit"]
NO_IDEA = re.compile(r"^\s*(i\s*(do not|don't|dont)\s*know|no idea|not sure|idk|pass|skip)\b", re.I)
S_KW = ["when i was", "during my", "in my", "at my", "last semester", "last year", "our team", "the project", "once,", "there was a", "in a project", "in college", "internship", "hackathon", "situation", "context"]
T_KW = ["my task", "i was responsible", "i had to", "i needed to", "my role", "goal was", "objective", "i was asked", "needed to", "responsible for", "the challenge"]
A_KW = ["i decided", "i built", "i implemented", "i organized", "i organised", "i created", "i wrote", "i proposed", "i led", "i took", "i started", "i reached out", "i set up", "i analysed", "i analyzed", "i designed", "i talked", "i asked", "i learned how", "i broke", "i divided", "i fixed", "i discussed", "i refactored", "i debugged", "i prioritized"]
R_KW = ["as a result", "result", "outcome", "improved", "reduced", "increased", "saved", "delivered", "completed", "achieved", "%", "finally we", "ended up", "won", "shipped", "passed"]
REF_KW = ["i learned", "lesson", "next time", "in hindsight", "i realized", "i realised", "would do differently", "takeaway", "going forward", "i now"]


class LLMEval(BaseModel):
    score: float = Field(ge=0, le=100)
    strengths: list[str] = []
    mistakes: list[str] = []
    missing_concepts: list[str] = []
    improved_outline: list[str] = []
    follow_up_topic: str = ""
    practice_exercise: str = ""


def _has(text: str, kws: list[str]) -> int:
    return sum(1 for k in kws if k in text)


def _words(text: str) -> int:
    return len(re.findall(r"\w+", text))


def _clip(x: float) -> float:
    return max(0.0, min(1.0, x))


def group_coverage(text: str, q: dict) -> list[dict]:
    t = text.lower()
    res = []
    for g in q.get("concept_groups", []):
        kws = g.get("keywords", [])
        need = max(1, int(g.get("min_match", 1)))
        hit = [k for k in kws if k.lower() in t]
        res.append({"name": g["name"], "weight": g.get("weight", 1), "matched": hit, "need": need,
                    "coverage": _clip(len(hit) / need)})
    return res


def evaluate_offline(q: dict, answer: str) -> dict:
    text = answer.strip()
    t = text.lower()
    n = _words(text)
    if not text or NO_IDEA.match(text) or n < 3:
        return _pack(q, {d: 0.0 for d in (STAR_DIMS if q.get("star") else DIMENSIONS)}, [], 0.0, "no substantive answer", offline=True)
    groups = group_coverage(text, q)
    tw = sum(g["weight"] for g in groups) or 1
    cov = sum(g["weight"] * g["coverage"] for g in groups) / tw
    strict = sum(g["weight"] for g in groups if g["coverage"] >= 1) / tw
    mis = [m for m in q.get("misconceptions", []) if all(k.lower() in t for k in m.get("keywords", []))]
    penalty = 0.25 * len(mis)
    if q.get("star"):
        dims = {
            "situation": _clip(_has(t, S_KW) / 2), "task": _clip(_has(t, T_KW) / 1.5),
            "action": _clip((_has(t, A_KW) + t.count(" i ")) / 3), "result": _clip(_has(t, R_KW) / 2 + (0.3 if re.search(r"\d", t) else 0)),
            "specificity": _clip((len(re.findall(r"\d+", t)) + _has(t, ["for example", "specifically", "for instance"])) / 3 + min(n, 150) / 300),
            "reflection": _clip(_has(t, REF_KW) / 1.5),
        }
        base = sum(STAR_W[k] * v for k, v in dims.items())
        score = 100 * _clip(0.75 * base + 0.25 * cov - penalty)
        if n < 40:
            score = min(score, 45)
        return _pack(q, dims, groups, score, "", offline=True, mis=mis)
    sent = max(1, len(re.findall(r"[.!?]+", text)))
    avg_len = n / sent
    clarity = _clip((1 if 35 <= n <= 300 else n / 35 if n < 35 else 300 / n) * (1 if avg_len <= 32 else 32 / avg_len))
    dims = {
        "technical_correctness": _clip(0.6 * strict + 0.4 * cov - penalty),
        "completeness": _clip(cov),
        "conceptual_understanding": _clip(0.6 * cov + 0.4 * _clip(_has(t, REASON) / 2)) * (1 if cov > 0.15 else 0.4),
        "problem_solving": _clip(0.6 * cov + 0.4 * _clip(_has(t, REASON + STRUCT) / 4)),
        "clarity": clarity,
        "edge_cases": _clip(_has(t, EDGE) / 2) * (1 if cov > 0.15 else 0.4),
        "trade_offs": _clip(_has(t, TRADE) / 2) * (1 if cov > 0.15 else 0.4),
        "structure": _clip(_has(t, STRUCT) / 3),
        "relevance": _clip(cov * 2) if cov < 0.5 else 1.0,
    }
    # Edge/trade-off dims only carry weight proportional to question difficulty (easy questions don't demand them)
    w = dict(WEIGHTS)
    d = q.get("difficulty", 2)
    if d == 1:
        w["edge_cases"] *= .3; w["trade_offs"] *= .3
    s = sum(w.values())
    score = 100 * sum(w[k] * dims[k] for k in dims) / s
    if n < 20:
        score = min(score, 40)
    return _pack(q, dims, groups, score, "", offline=True, mis=mis)


def _pack(q, dims, groups, score, note, offline=True, mis=None):
    mis = mis or []
    missed = [g["name"] for g in groups if g["coverage"] < 0.5]
    partial = [g["name"] for g in groups if 0.5 <= g["coverage"] < 1]
    strengths = [f"Covered: {g['name']}" for g in groups if g["coverage"] >= 1][:4]
    if dims.get("structure", 0) >= .6:
        strengths.append("Well-structured answer")
    if dims.get("action", 0) >= .6:
        strengths.append("Clear personal actions (uses 'I')")
    mistakes = [m["text"] for m in mis]
    if note:
        mistakes.append(note)
    incomplete = bool(groups) and (sum(g["weight"] * g["coverage"] for g in groups) / (sum(g["weight"] for g in groups) or 1)) < 0.5
    if q.get("star"):
        for k in ("situation", "task", "result", "reflection", "specificity"):
            if dims.get(k, 1) < 0.4:
                missed.append(f"STAR element: {k}")
        incomplete = any(dims.get(k, 1) < 0.35 for k in ("action", "result"))
    return {
        "score": round(score, 1), "dimensions": {k: round(v, 2) for k, v in dims.items()},
        "evaluator": "offline-rubric (keyword/concept-coverage, deterministic)", "evaluator_kind": "rubric",
        "label": "Rubric-based (keyword and concept coverage). Weaker than an LLM judge; it checks that expected ideas are mentioned, not that reasoning is sound.",
        "concept_coverage": [{"name": g["name"], "coverage": round(g["coverage"], 2), "matched": g["matched"]} for g in groups],
        "strengths": strengths, "mistakes": mistakes, "missing_concepts": missed, "partial_concepts": partial,
        "improved_outline": q.get("model_outline", []),
        "follow_up_topic": (missed or partial or [q["topic"]])[0],
        "practice_exercise": f"Explain '{q['topic']}' aloud in under 90 seconds covering: " + ", ".join((missed + partial)[:3] or [g['name'] for g in groups[:3]]) + ".",
        "incomplete": incomplete, "misconceptions": [m["text"] for m in mis],
    }


def evaluate(q: dict, answer: str) -> dict:
    ev = evaluate_offline(q, answer)
    if llm.is_live() and answer.strip():
        system = ("You are a strict but fair technical interviewer scoring one answer. Respond with JSON only: "
                  '{"score":0-100,"strengths":[],"mistakes":[],"missing_concepts":[],"improved_outline":[],"follow_up_topic":"","practice_exercise":""}. '
                  "Judge only what the candidate wrote. Do not reveal a full model solution; keep improved_outline to short bullets.")
        user = f"Question: {q['question']}\nExpected ideas: {[g['name'] for g in q.get('concept_groups', [])]}\nCandidate answer:\n{answer[:4000]}"
        r = llm.complete_json(LLMEval, system, user)
        if r:
            ev["rubric_score"] = ev["score"]
            ev["llm_score"] = r.score
            ev["score"] = round(0.5 * ev["score"] + 0.5 * r.score, 1)
            ev["strengths"] = (r.strengths + ev["strengths"])[:6]
            ev["mistakes"] = (r.mistakes + ev["mistakes"])[:6]
            ev["missing_concepts"] = r.missing_concepts or ev["missing_concepts"]
            ev["improved_outline"] = r.improved_outline or ev["improved_outline"]
            ev["follow_up_topic"] = r.follow_up_topic or ev["follow_up_topic"]
            ev["practice_exercise"] = r.practice_exercise or ev["practice_exercise"]
            ev["evaluator"] = f"live-llm ({llm.provider()}) blended 50/50 with rubric"
            ev["evaluator_kind"] = "llm+rubric"
            ev["label"] = "Blend of rubric score (objective, keyword-based) and subjective AI judgement."
    return ev
