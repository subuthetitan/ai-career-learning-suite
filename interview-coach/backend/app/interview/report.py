from __future__ import annotations
from datetime import datetime, timedelta, timezone
from ..core.taxonomy import skill_name
from ..core.activity import now_iso


def build_report(s: dict) -> dict:
    ans = s["answers"]
    main = [a for a in ans if not a["is_followup"]]
    scores = [a["score"] for a in ans]
    # primary questions weigh 1, follow-ups 0.5
    num = sum(a["score"] * (0.5 if a["is_followup"] else 1) for a in ans)
    den = sum(0.5 if a["is_followup"] else 1 for a in ans) or 1
    overall = round(num / den, 1) if ans else 0.0
    by_skill: dict[str, list[float]] = {}
    for a in ans:
        for sk in a["skill_ids"][:2]:
            by_skill.setdefault(sk, []).append(a["score"])
    skill_scores = {k: round(sum(v) / len(v), 1) for k, v in by_skill.items()}
    weak = sorted(skill_scores, key=skill_scores.get)[:3]
    weaknesses = [{"skill_id": k, "name": skill_name(k), "score": skill_scores[k]} for k in weak if skill_scores[k] < 70]
    missing: dict[str, int] = {}
    for a in ans:
        for m in a["evaluation"].get("missing_concepts", []):
            missing[m] = missing.get(m, 0) + 1
    priorities = [f"Revisit: {m}" for m, _ in sorted(missing.items(), key=lambda x: -x[1])[:5]]
    best = max(ans, key=lambda a: a["score"], default=None)
    strengths = list(dict.fromkeys(x for a in ans for x in a["evaluation"].get("strengths", [])))[:5]
    if overall >= 75: summary = "Strong performance: most expected concepts were covered. Focus on edge cases and trade-offs to move to the next level."
    elif overall >= 50: summary = "Solid base with gaps. Several expected concepts were missing or only partially covered; targeted revision will help."
    else: summary = "Fundamentals need work in this area. Use the improved-answer outlines below and the recommended practice before your next session."
    nxt = weaknesses[0]["name"] if weaknesses else "a harder question set"
    return {
        "session_id": s["session_id"], "type": s["session_type"], "overall_score": overall, "summary": summary,
        "evaluator_note": "Scores come from " + (ans[0]["evaluation"]["evaluator"] if ans else "n/a") + ". Rubric scores check concept coverage, not correctness of reasoning.",
        "questions": [{"question": a["question"], "topic": a["topic"], "is_followup": a["is_followup"], "answer": a["answer"], "score": a["score"],
                       "dimensions": a["evaluation"].get("dimensions", {}), "strengths": a["evaluation"].get("strengths", []),
                       "mistakes": a["evaluation"].get("mistakes", []), "missing_concepts": a["evaluation"].get("missing_concepts", []),
                       "improved_outline": a["evaluation"].get("improved_outline", []), "practice_exercise": a["evaluation"].get("practice_exercise", "")} for a in ans],
        "skill_scores": skill_scores, "weaknesses": weaknesses, "strengths": strengths, "improvement_priorities": priorities,
        "best_topic": best["topic"] if best else None, "suggested_next_session": f"A {s['difficulty_mode'] if s['difficulty_mode'] != 'adaptive' else 'adaptive'} {s['session_type']} session focused on {nxt}.",
        "primary_questions": len(main), "follow_ups": len(ans) - len(main),
    }


def schedule_revision(db, profile_id: str, answers: list[dict]) -> int:
    """Concepts answered poorly enter the spaced-repetition queue (due tomorrow)."""
    n = 0
    due = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%d")
    for a in answers:
        if a["score"] < 60:
            for sk in a["skill_ids"][:1]:
                db.execute("""INSERT INTO srs_items(profile_id,skill_id,topic,ease,interval_days,due,reps,lapses) VALUES(?,?,?,2.3,1,?,0,1)
                              ON CONFLICT(profile_id,skill_id,topic) DO UPDATE SET lapses=lapses+1, interval_days=1, due=excluded.due, ease=MAX(1.3, ease-0.2)""",
                           (profile_id, sk, a["topic"], due))
                n += 1
    return n
