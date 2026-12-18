import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

import pytest

from app.core.taxonomy import valid_skill
from app.resume.parser import (ResumeError, build_question_set, extract_pdf_text, parse_resume_text, project_questions)

SAMPLE = """Asha Rao
asha@example.com | +91 99999 99999

Summary
Third year CSE student.

Education
B.E. Computer Science, Example Institute of Technology, 2024 - 2028
CGPA 8.4

Skills
Languages: Python, Java, C++, SQL
Frameworks: React, FastAPI, Flask
Tools: Git, Docker, MySQL

Projects
Campus Bus Tracker | React, FastAPI, SQLite
- Built live bus location map used by 300 students
- Designed REST API and SQLite schema; reduced lookup time by 40%
Challenges: GPS data arrived out of order

Expense Splitter
- Android app in Java with Firebase
- Implemented group balances and settle-up

Experience
Web Intern - Example Labs, Jun 2025 - Aug 2025
- Fixed UI bugs in a React dashboard
"""


def test_parse_sample():
    r = parse_resume_text(SAMPLE)
    assert {"Python", "Java", "C++", "SQL"} <= set(r["languages"])
    assert {"React", "FastAPI", "Docker", "MySQL"} <= set(r["technologies"])
    names = [p["name"] for p in r["projects"]]
    assert "Campus Bus Tracker" in names and "Expense Splitter" in names
    bus = next(p for p in r["projects"] if p["name"] == "Campus Bus Tracker")
    assert "FastAPI" in bus["technologies"] and "SQLite" in bus["technologies"]
    assert "40%" in bus["results"]
    assert r["experience"] and "Jun 2025" in r["experience"][0]["period"]
    assert r["education"]
    assert {"projects", "skills", "education", "experience"} <= set(r["sections_found"])


def test_contact_details_not_extracted():
    r = parse_resume_text(SAMPLE)
    blob = str(r)
    assert "asha@example.com" not in blob and "99999" not in blob


def test_no_false_positive_single_letter_languages():
    r = parse_resume_text("Skills\nTeam player and good at R&D, goes to class\n\nProjects\nNotes app\n- Plain text only")
    assert "R" not in r["languages"] and "C" not in r["languages"] and "Go" not in r["languages"]


def test_questions_grounded_and_no_invented_results():
    p = {"name": "Campus Bus Tracker", "technologies": ["React", "FastAPI", "SQLite"], "description": "bus map", "responsibilities": "", "challenges": "", "results": ""}
    qs = project_questions(p)
    assert all("Campus Bus Tracker" in q["question"] for q in qs)
    assert any("FastAPI" in q["question"] for q in qs)
    assert not any("You state this result" in q["question"] for q in qs)
    assert any(q["category"] == "scaling" for q in qs) and any(q["category"] == "limitations" for q in qs)
    p["results"] = "cut lookup time by 40%"
    assert any("40%" in q["question"] for q in project_questions(p))


def test_question_set_valid_skill_ids_and_unique_ids():
    r = parse_resume_text(SAMPLE)
    qs = build_question_set(r)
    assert len(qs) >= 15
    assert len({q["id"] for q in qs}) == len(qs)
    for q in qs:
        assert q["skill_ids"] and all(valid_skill(s) for s in q["skill_ids"]), q
        assert 1 <= q["difficulty"] <= 3 and q["type"] in ("project", "resume")


def _make_pdf(text: str) -> bytes:
    # minimal single-page PDF with one text line per row
    lines = text.split("\n")
    content = "BT /F1 11 Tf 40 780 Td 14 TL " + " ".join(f"({l.replace('(', '').replace(')', '')}) Tj T*" for l in lines) + " ET"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            f"<< /Length {len(content)} >>\nstream\n{content}\nendstream", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out = b"%PDF-1.4\n"
    offs = []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for o in offs:
        out += f"{o:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


def test_pdf_extraction_roundtrip():
    pdf = _make_pdf("Skills\nPython, Java, React\nProjects\nChat App\nBuilt with FastAPI and Redis for messaging")
    text = extract_pdf_text(pdf)
    assert "Python" in text and "Chat App" in text
    assert "Redis" in parse_resume_text(text)["technologies"]


def test_pdf_rejections():
    with pytest.raises(ResumeError):
        extract_pdf_text(b"not a pdf at all")
    with pytest.raises(ResumeError):
        extract_pdf_text(b"%PDF-1.4\n" + b"0" * (6 * 1024 * 1024))
    with pytest.raises(ResumeError):
        extract_pdf_text(b"%PDF-1.4\ngarbage")
