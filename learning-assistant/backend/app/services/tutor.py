"""Tutor modes, grounded answers with validated citations, and the Socratic evaluator.
Numbers always come from solvers.py; the LLM (live mode only) writes prose around retrieved context."""
from __future__ import annotations

import re

from .. import solvers
from ..providers import ProviderError, llm
from .retrieval import tokenize

MODES = {
    "explain": "Explain from the beginning",
    "analogy": "Explain with an analogy",
    "diagram": "Explain with a diagram",
    "exam": "Exam-oriented answer",
    "socratic": "Interactive questioning (Socratic)",
    "revision": "Quick revision",
    "compare": "Compare two concepts",
    "numerical": "Numerical problem solving",
}
DIAGRAM_FOR = {"tcp": "handshake", "dns": "dns", "ftp": "ftp", "http": "http", "flow-control": "sliding",
               "error-detection": "crc", "subnetting": "subnet", "ip-addressing": "subnet", "binary": "subnet",
               "routing-dv": "routing", "routing-ls": "routing", "congestion": "congestion", "layering": "layers"}
OFFLINE_LABEL = "Offline demo mode: composed from the built-in notes by deterministic templates (no AI model)."


def _sec(heading: str, body: str | None = None, bullets: list[str] | None = None) -> dict:
    return {"heading": heading, "body": body, "bullets": bullets}


def _first_sentences(text: str, n: int = 2) -> str:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return " ".join(parts[:n])


def _live(system_extra: str, topic: dict, mode: str, question: str, context: str) -> list[dict] | None:
    if not llm.live:
        return None
    sys = ("You are a patient university tutor for Computer Networks. Use ONLY the supplied context for facts. "
           "Never perform arithmetic yourself; if numbers are needed say that the solver tool computes them. " + system_extra)
    prompt = f"Mode: {MODES[mode]}\nTopic: {topic['name']}\nStudent request: {question or topic['name']}\n\nContext:\n{context}\n\nWrite a clear, well-structured answer."
    try:
        return [_sec("Tutor response (live AI)", llm.complete(sys, prompt))]
    except ProviderError:
        return None


def teach(topic: dict, mode: str, question: str = "", other: dict | None = None, extra_context: str = "") -> dict:
    """Return {mode, topic, sections, diagram, source}. Offline templates use real topic notes."""
    b = topic["body"]
    ctx = f"{topic['name']}: {b.get('explanation', '')}\nExample: {b.get('example', '')}\n{extra_context}"
    out = {"mode": mode, "mode_label": MODES.get(mode, mode), "topic_id": topic["id"], "topic_name": topic["name"],
           "diagram": DIAGRAM_FOR.get(topic["id"]), "sections": [], "offline": not llm.live}
    if mode == "compare" and other:
        ob = other["body"]
        live = _live("Compare as a table-like list of differences.", topic, mode, question,
                     ctx + f"\n\nSecond concept - {other['name']}: {ob.get('explanation', '')}")
        if live:
            out["sections"], out["offline"] = live, False
        else:
            out["sections"] = [
                _sec(f"{topic['name']}", _first_sentences(b.get("explanation", ""), 3)),
                _sec(f"{other['name']}", _first_sentences(ob.get("explanation", ""), 3)),
                _sec(f"Key points - {topic['name']}", None, b.get("revision", [])[:4]),
                _sec(f"Key points - {other['name']}", None, ob.get("revision", [])[:4]),
                _sec("Typical mix-ups to avoid", None, (b.get("mistakes", [])[:2] + ob.get("mistakes", [])[:2])),
            ]
            out["source"] = OFFLINE_LABEL
        return out
    live = _live({"analogy": "Use one concrete everyday analogy, then say where it breaks down.",
                  "exam": "Structure as a 5-mark exam answer with a definition, key points and an example.",
                  "revision": "Give crisp bullet points only.",
                  "diagram": "Describe the diagram step by step.",
                  "explain": "Teach from first principles, then give an example."}.get(mode, ""), topic, mode, question, ctx) \
        if mode in ("explain", "analogy", "exam", "revision", "diagram") else None
    if live:
        out["sections"], out["offline"] = live, False
        out["source"] = f"Live AI ({llm.provider.name}) using built-in notes as context."  # type: ignore[union-attr]
        return out
    out["source"] = OFFLINE_LABEL
    if mode == "analogy":
        if b.get("analogy"):
            out["sections"] = [_sec("Analogy", b["analogy"]), _sec("The technical idea", _first_sentences(b["explanation"], 3)),
                               _sec("Where the analogy stops", "An analogy is a thinking aid. Check the precise rules in the notes; use the worked example below.", None),
                               _sec("Worked example", b.get("example"))]
        else:
            out["sections"] = [_sec("No authored analogy for this topic", "This offline demo only has hand-written analogies for some topics. Showing the plain explanation instead."),
                               _sec("Explanation", b.get("explanation")), _sec("Worked example", b.get("example"))]
    elif mode == "exam":
        pts = b.get("revision", [])
        out["sections"] = [_sec("Definition / introduction", _first_sentences(b.get("explanation", ""), 2)),
                           _sec("Points to write for full marks", None, pts),
                           _sec("Example to include", b.get("example")),
                           _sec("Likely exam questions", None, b.get("exam", [])),
                           _sec("Avoid losing marks", None, b.get("mistakes", []))]
    elif mode == "revision":
        out["sections"] = [_sec("Quick revision", None, b.get("revision", [])), _sec("Remember the traps", None, b.get("mistakes", []))]
    elif mode == "diagram":
        d = DIAGRAM_FOR.get(topic["id"])
        out["sections"] = [_sec("Diagram", f"Open the interactive '{d}' diagram below and step through it." if d else "No interactive diagram exists for this topic; showing the explanation."),
                           _sec("What to notice", b.get("explanation")), _sec("Worked example", b.get("example"))]
    else:  # explain (default)
        out["sections"] = [_sec("Explanation", b.get("explanation")), _sec("Worked example", b.get("example")),
                           _sec("Common mistakes", None, b.get("mistakes", [])), _sec("Quick revision", None, b.get("revision", []))]
    out["sections"] = [s for s in out["sections"] if s.get("body") or s.get("bullets")]
    return out


# ------------------------------------------------------------------ numerical
def numerical(kind: str | None, params: dict | None, question: str | None) -> dict:
    """Deterministic solver. If kind is None, try to parse the free-text question."""
    if kind is None:
        det = solvers.detect_numeric_query(question or "")
        if not det:
            raise solvers.SolverError("Could not recognise a numeric problem. Try e.g. '192.168.10.77/26 network address' or choose a solver.")
        kind, params = det
    res = solvers.solve(kind, params or {})
    return {"solver": kind, "params": params, "result": res["result"], "steps": res["steps"],
            "computed_by": "deterministic Python solver (the language model never does the arithmetic)"}


# ------------------------------------------------------------------ grounded answers
def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text)) if len(s.strip()) > 20]


def extractive_answer(question: str, hits: list[dict], max_sent: int = 4) -> tuple[str, list[dict]]:
    import math
    qt = set(tokenize(question))
    sents = [(ci, si, s_, set(tokenize(s_))) for ci, h in enumerate(hits[:4]) for si, s_ in enumerate(_sentences(h["text"]))]
    n = len(sents) or 1
    # rare query terms (e.g. "handshake") matter more than ubiquitous ones (e.g. "tcp")
    w = {t: math.log(1 + n / (1 + sum(1 for x in sents if t in x[3]))) for t in qt}
    tot = sum(w.values()) or 1.0
    cand = []
    for ci, si, s_, toks in sents:
        ov = sum(w[t] for t in qt & toks)
        if ov:
            cand.append((ov / tot + 0.05 * hits[ci]["score"] - 0.01 * si, ci, si, s_))
    cand.sort(reverse=True)
    picked = cand[:max_sent - 1]
    if picked:  # add the sentence that follows the best match, for context
        _, bci, bsi, _s = picked[0]
        nxt = next((x for x in sents if x[0] == bci and x[1] == bsi + 1), None)
        if nxt and all(nxt[3] != c[3] for c in picked):
            picked.append((0.0, nxt[0], nxt[1], nxt[2]))
    top = sorted(picked, key=lambda c: (c[1], c[2]))
    if not top:
        top = [(0, 0, 0, _sentences(hits[0]["text"])[0] if _sentences(hits[0]["text"]) else hits[0]["text"][:200])]
    used: list[int] = []
    parts = []
    for _, ci, _, s in top:
        if ci not in used:
            used.append(ci)
        parts.append(f"{s} [{used.index(ci) + 1}]")
    cites = []
    for n, ci in enumerate(used, 1):
        h = hits[ci]
        cites.append({"n": n, "chunk_id": h["id"], "doc_id": h["doc_id"], "doc_name": h["doc_name"], "page": h["page"],
                      "heading": h["heading"], "snippet": h["snippet"], "score": h["score"], "source": h["source"],
                      "topic_id": h.get("topic_id")})
    return " ".join(parts), cites


def live_grounded(question: str, hits: list[dict]) -> tuple[str, list[dict], dict] | None:
    """LLM answer from retrieved context only. Citation markers are validated against the retrieved set."""
    if not llm.live:
        return None
    ctx = "\n\n".join(f"[{i + 1}] ({h['doc_name']}, page {h['page']}) {h['text']}" for i, h in enumerate(hits))
    sys = ("Answer ONLY from the numbered context. Cite sources as [n]. If the context does not contain the answer, "
           "reply exactly: NOT_IN_MATERIAL. Never invent citations.")
    try:
        raw = llm.complete(sys, f"Context:\n{ctx}\n\nQuestion: {question}")
    except ProviderError:
        return None
    if "NOT_IN_MATERIAL" in raw:
        return "NOT_IN_MATERIAL", [], {"valid": [], "dropped": []}
    refs = [int(x) for x in re.findall(r"\[(\d+)\]", raw)]
    valid = sorted({r for r in refs if 1 <= r <= len(hits)})
    dropped = sorted({r for r in refs if not 1 <= r <= len(hits)})
    text = re.sub(r"\[(\d+)\]", lambda m: m.group(0) if int(m.group(1)) in valid else "", raw).strip()
    if not valid:
        return None  # unverifiable: caller falls back to extractive answer
    remap = {old: new for new, old in enumerate(valid, 1)}
    text = re.sub(r"\[(\d+)\]", lambda m: f"[{remap[int(m.group(1))]}]", text)
    cites = []
    for old in valid:
        h = hits[old - 1]
        cites.append({"n": remap[old], "chunk_id": h["id"], "doc_id": h["doc_id"], "doc_name": h["doc_name"], "page": h["page"],
                      "heading": h["heading"], "snippet": h["snippet"], "score": h["score"], "source": h["source"],
                      "topic_id": h.get("topic_id")})
    return text, cites, {"valid": valid, "dropped": dropped}


def general_answer(question: str) -> str | None:
    """Clearly labelled general-knowledge answer. Live mode only."""
    if not llm.live:
        return None
    try:
        return llm.complete("You are a Computer Networks tutor. Answer concisely. Do not do arithmetic; say a solver should be used.", question)
    except ProviderError:
        return None


# ------------------------------------------------------------------ Socratic
def _key_tokens(s: str) -> set[str]:
    return set(tokenize(s))


def socratic_start(topic: dict) -> dict:
    return {"question": f"Before I explain anything: in your own words, what problem does '{topic['name']}' solve, and how does it work at a high level?",
            "hint": "Think about what would go wrong without it."}


def socratic_evaluate(topic: dict, reply: str) -> dict:
    """Deterministic: compares the reply with the topic's key points (token coverage). Returns verdict + next step."""
    pts = topic["body"].get("revision") or [topic["body"].get("explanation", "")]
    rt = _key_tokens(reply)
    matched, missed = [], []
    for p in pts:
        kt = _key_tokens(p)
        cov = len(kt & rt) / (len(kt) or 1)
        (matched if cov >= 0.34 else missed).append((p, round(cov, 2)))
    frac = len(matched) / len(pts)
    understood = frac >= 0.5 and len(reply.split()) >= 8
    return {"matched": [m[0] for m in matched], "missed": [m[0] for m in missed], "coverage": round(frac, 2),
            "understood": understood, "grader": "deterministic key-point token coverage"}


def socratic_next(topic: dict, ev: dict, turn: int) -> dict:
    if ev["understood"]:
        ex = (topic["body"].get("exam") or [None])[min(turn, max(0, len(topic["body"].get("exam") or []) - 1))]
        q = f"Good. Now push further: {ex}" if ex else "Good. Give an example of where this appears in real networks."
        return {"question": q, "feedback": "You covered the main ideas. Moving to a harder question."}
    target = ev["missed"][0] if ev["missed"] else topic["body"].get("explanation", "")
    words = target.split()
    stub = " ".join(words[: max(4, len(words) // 2)])
    return {"question": f"You are close. Complete this thought in your own words: \"{stub} ...\"",
            "feedback": "Some key ideas were missing, so let us approach it differently."}
