"""Deterministic resume parsing + grounded question generation (offline-capable).

Heuristics only: section-header detection, vocabulary matching, bullet grouping.
They are approximate -- the UI makes the user review and edit everything.
Contact details (email, phone, address) are intentionally NOT extracted or stored.
"""
from __future__ import annotations

import io
import re
from typing import Any

MAX_PDF_BYTES = 5 * 1024 * 1024
MAX_PAGES = 8
MAX_TEXT_CHARS = 40_000

LANGUAGES = {
    "python": "Python", "java": "Java", "javascript": "JavaScript", "typescript": "TypeScript", "c++": "C++",
    "c": "C", "c#": "C#", "go": "Go", "golang": "Go", "rust": "Rust", "kotlin": "Kotlin", "swift": "Swift",
    "php": "PHP", "ruby": "Ruby", "sql": "SQL", "r": "R", "dart": "Dart", "scala": "Scala", "matlab": "MATLAB",
    "html": "HTML", "css": "CSS", "bash": "Bash",
}
TECHNOLOGIES = {
    "react": "React", "next.js": "Next.js", "nextjs": "Next.js", "angular": "Angular", "vue": "Vue", "node.js": "Node.js", "nodejs": "Node.js",
    "express": "Express", "django": "Django", "flask": "Flask", "fastapi": "FastAPI", "spring boot": "Spring Boot", "spring": "Spring",
    "tailwind": "Tailwind CSS", "bootstrap": "Bootstrap", "redux": "Redux", "flutter": "Flutter", "android": "Android",
    "mysql": "MySQL", "postgresql": "PostgreSQL", "postgres": "PostgreSQL", "mongodb": "MongoDB", "sqlite": "SQLite", "redis": "Redis",
    "firebase": "Firebase", "supabase": "Supabase", "docker": "Docker", "kubernetes": "Kubernetes", "git": "Git", "github": "GitHub",
    "aws": "AWS", "azure": "Azure", "gcp": "GCP", "linux": "Linux", "kafka": "Kafka", "rabbitmq": "RabbitMQ", "graphql": "GraphQL",
    "rest": "REST", "jwt": "JWT", "tensorflow": "TensorFlow", "pytorch": "PyTorch", "scikit-learn": "scikit-learn", "sklearn": "scikit-learn",
    "pandas": "pandas", "numpy": "NumPy", "opencv": "OpenCV", "langchain": "LangChain", "langgraph": "LangGraph", "chromadb": "ChromaDB",
    "unity": "Unity", "arduino": "Arduino", "raspberry pi": "Raspberry Pi", "power bi": "Power BI", "tableau": "Tableau", "excel": "Excel",
    "jenkins": "Jenkins", "nginx": "Nginx", "figma": "Figma", "websocket": "WebSockets", "socket.io": "Socket.IO", "three.js": "Three.js",
}
# vocabulary -> taxonomy skill ids (only for evidence-free *hints*, never used as mastery)
SKILL_HINTS = {
    "Python": "lang-python", "Java": "lang-java", "JavaScript": "lang-js", "TypeScript": "lang-js", "C++": "lang-cpp",
    "SQL": "dbms", "MySQL": "dbms", "PostgreSQL": "dbms", "MongoDB": "dbms", "SQLite": "dbms",
    "Linux": "os", "REST": "networks", "WebSockets": "networks",
}
SECTION_ALIASES = {
    "skills": ["skills", "technical skills", "core competencies", "technologies", "tech stack", "skills & tools"],
    "projects": ["projects", "academic projects", "personal projects", "key projects", "project work", "selected projects"],
    "experience": ["experience", "work experience", "internships", "internship", "professional experience", "employment", "work history"],
    "education": ["education", "academic background", "academics", "qualifications"],
    "certifications": ["certifications", "certificates", "courses", "achievements", "awards", "extracurricular", "activities"],
    "summary": ["summary", "objective", "profile", "about me", "career objective"],
}
HEADER_LOOKUP = {a: k for k, v in SECTION_ALIASES.items() for a in v}
BULLET = re.compile(r"^\s*(?:[-*•●▪‣–>]|\d+[.)])\s+")


class ResumeError(ValueError):
    pass


def extract_pdf_text(data: bytes) -> str:
    """Extract text in memory. Raises ResumeError on bad input. The caller never writes the file to disk."""
    if len(data) > MAX_PDF_BYTES:
        raise ResumeError(f"File too large (limit {MAX_PDF_BYTES // (1024 * 1024)} MB).")
    if not data.startswith(b"%PDF-"):
        raise ResumeError("Not a PDF file (missing %PDF header).")
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ResumeError("Encrypted PDFs are not supported.")
        if len(reader.pages) > MAX_PAGES:
            raise ResumeError(f"Too many pages (limit {MAX_PAGES}).")
        text = "\n".join((p.extract_text() or "") for p in reader.pages)
    except ResumeError:
        raise
    except Exception as e:  # corrupt PDF etc.
        raise ResumeError(f"Could not read the PDF ({type(e).__name__}).") from e
    text = text.strip()
    if len(text) < 30:
        raise ResumeError("No extractable text found (scanned image PDFs are not supported; paste the text instead).")
    return text[:MAX_TEXT_CHARS]


def _find_terms(text: str, vocab: dict[str, str]) -> list[str]:
    low = " " + text.lower() + " "
    found: list[str] = []
    for key, canon in vocab.items():
        pat = r"(?<![A-Za-z0-9+#.])" + re.escape(key) + r"(?![A-Za-z0-9+#]|\.[A-Za-z])"
        if key in ("c", "r", "go"):
            # single letters are noisy: only accept inside a skills-like list context
            if not re.search(r"(?:[,:/|]\s*)" + re.escape(key) + r"\s*(?:[,;/|]|$)", text.lower(), re.M):
                continue
        if re.search(pat, low) and canon not in found:
            found.append(canon)
    return found


def split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    cur = "header"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            sections.setdefault(cur, []).append("")
            continue
        key = re.sub(r"[^a-z& ]", "", line.lower()).strip()
        if key in HEADER_LOOKUP and len(line) <= 40:
            cur = HEADER_LOOKUP[key]
            sections.setdefault(cur, [])
            continue
        sections.setdefault(cur, []).append(line)
    return sections


def _blocks(lines: list[str]) -> list[list[str]]:
    """Group lines into entries: blank line separated, or a non-bullet line following bullets starts a new entry."""
    blocks: list[list[str]] = []
    cur: list[str] = []
    prev_bullet = False
    for ln in lines:
        if not ln:
            if cur:
                blocks.append(cur)
                cur = []
            prev_bullet = False
            continue
        is_b = bool(BULLET.match(ln))
        if cur and prev_bullet and not is_b and len(ln) < 90:
            blocks.append(cur)
            cur = []
        cur.append(ln)
        prev_bullet = is_b
    if cur:
        blocks.append(cur)
    return blocks


def _clean(s: str) -> str:
    return BULLET.sub("", s).strip(" -|:–")


def parse_projects(lines: list[str]) -> list[dict[str, Any]]:
    out = []
    for b in _blocks(lines):
        first = _clean(b[0])
        if not first or len(first) < 3:
            continue
        title = re.split(r"\s+[|–—-]\s+|\s*\(", first)[0].strip(" :")[:90]
        body = [_clean(x) for x in b[1:]] if len(b) > 1 else []
        desc = " ".join(body) if body else first
        techs = _find_terms(" ".join(b), {**LANGUAGES, **TECHNOLOGIES})
        m = re.search(r"(?:tech(?:nologies)?(?: stack)?|built with|tools|stack)\s*[:\-]\s*(.+)", " ".join(b), re.I)
        if m:
            for t in re.split(r"[,;/|]", m.group(1)):
                t = t.strip(" .")
                if 1 < len(t) < 30:
                    canon = {**LANGUAGES, **TECHNOLOGIES}.get(t.lower(), t)
                    if canon not in techs:
                        techs.append(canon)
        out.append({"name": title or first[:60], "description": desc[:600], "technologies": techs[:12],
                    "responsibilities": "", "challenges": "", "results": _extract_result(" ".join(b))})
    return out[:10]


def _extract_result(text: str) -> str:
    m = re.search(r"([^.]*\b\d+(?:\.\d+)?\s?(?:%|x|ms|users|requests|seconds|s|k|\+)[^.]*)\.?", text)
    return m.group(1).strip()[:200] if m else ""


def parse_experience(lines: list[str]) -> list[dict[str, Any]]:
    out = []
    for b in _blocks(lines):
        head = _clean(b[0])
        if not head:
            continue
        dates = re.search(r"((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*\d{4}|\d{4})\s*[-–—to]+\s*((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*\d{4}|\d{4}|present|current)", " ".join(b), re.I)
        out.append({"title": head[:120], "period": dates.group(0) if dates else "",
                    "details": " ".join(_clean(x) for x in b[1:])[:500],
                    "technologies": _find_terms(" ".join(b), {**LANGUAGES, **TECHNOLOGIES})[:10]})
    return out[:8]


def parse_education(lines: list[str]) -> list[str]:
    return [_clean(" ".join(b))[:200] for b in _blocks(lines) if _clean(" ".join(b))][:5]


def parse_resume_text(text: str) -> dict[str, Any]:
    text = text[:MAX_TEXT_CHARS]
    sec = split_sections(text)
    skills_text = "\n".join(sec.get("skills", []))
    all_text = text
    languages = _find_terms(skills_text or all_text, LANGUAGES) or _find_terms(all_text, LANGUAGES)
    technologies = _find_terms(skills_text, TECHNOLOGIES)
    for t in _find_terms(all_text, TECHNOLOGIES):
        if t not in technologies:
            technologies.append(t)
    projects = parse_projects(sec.get("projects", []))
    experience = parse_experience(sec.get("experience", []))
    education = parse_education(sec.get("education", []))
    hints = sorted({SKILL_HINTS[x] for x in languages + technologies if x in SKILL_HINTS})
    return {
        "languages": languages, "technologies": technologies, "projects": projects,
        "experience": experience, "education": education,
        "skill_hints": hints,
        "sections_found": [k for k in sec if k != "header" and any(sec[k])],
        "confidence_note": "Heuristic extraction; review and correct every field before saving.",
    }


# ---------------------------------------------------------------- questions ---
def _join(items: list[str], n: int = 3) -> str:
    items = [i for i in items if i][:n]
    if not items:
        return ""
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def project_questions(p: dict[str, Any]) -> list[dict[str, Any]]:
    """Grounded in the fields the user entered. Never presumes an achievement the user did not state."""
    name = (p.get("name") or "your project").strip()
    techs = p.get("technologies") or []
    t = _join(techs)
    qs: list[tuple[str, str, list[str], int, str]] = []  # (category, text, skills, difficulty, intent)
    qs.append(("overview", f"Give me a two-minute overview of {name}: what problem does it solve, and who would use it?", ["projects", "communication"], 1,
               "Checks clear problem framing and ability to summarise."))
    qs.append(("contribution", f"Which parts of {name} did you personally design or build, and which were done by others or by libraries?", ["projects", "behavioral"], 1,
               "Probes honest ownership."))
    if p.get("responsibilities"):
        qs.append(("contribution", f"You listed this responsibility in {name}: \"{p['responsibilities'][:140]}\". Walk me through a concrete example of doing it.", ["projects", "behavioral"], 2,
                   "Asks for a specific example of a stated responsibility."))
    if techs:
        qs.append(("technology", f"Why did you choose {t} for {name}? What alternatives did you consider and what did you give up?", ["projects", "system-design"], 2,
                   "Tests justification of technology choices."))
        qs.append(("technology", f"Explain how {techs[0]} is used inside {name}: what would break if you removed it?", ["projects"], 2,
                   "Tests depth in the technology listed."))
    kinds = " ".join(techs).lower() + " " + (p.get("description") or "").lower()
    if re.search(r"sql|mongo|postgres|sqlite|firebase|supabase|database|db", kinds):
        qs.append(("data", f"Describe the data model of {name}. Which queries are most common and how did you index or structure data for them?", ["dbms", "system-design"], 2,
                   "Probes schema design and access patterns."))
    if re.search(r"react|angular|vue|android|flutter|frontend|ui|web", kinds):
        qs.append(("frontend", f"How does state flow through the interface of {name}, and how did you handle loading and error states?", ["ds-hashing", "projects"], 2,
                   "Probes front-end design reasoning."))
    if re.search(r"api|rest|flask|django|fastapi|express|spring|node|server|backend", kinds):
        qs.append(("backend", f"Walk me through a request from the client to the database and back in {name}. Where could it fail?", ["networks", "system-design"], 2,
                   "Probes request-path understanding."))
    if re.search(r"ml|model|tensorflow|pytorch|scikit|neural|classif|predict|nlp|llm|rag|langchain", kinds):
        qs.append(("ml", f"How did you evaluate the model or pipeline in {name}, and what are its failure cases?", ["projects", "complexity"], 3,
                   "Probes evaluation rigor, not just training."))
    qs.append(("scaling", f"If {name} had 100 times more users, what would break first and how would you address it?", ["system-design"], 3,
               "Probes scaling and bottleneck thinking."))
    qs.append(("testing", f"How did you test {name}? What is not tested, and what bug taught you the most?", ["projects", "behavioral"], 2,
               "Probes quality practices and honest reflection."))
    qs.append(("limitations", f"What are the known limitations of {name}, and what would you do next if you had another month?", ["projects", "behavioral"], 2,
               "Rewards honest limitation awareness."))
    if p.get("challenges"):
        qs.append(("challenge", f"You mention this challenge in {name}: \"{p['challenges'][:140]}\". What options did you weigh and why did you pick your solution?", ["projects", "behavioral"], 2,
                   "Follows up on a stated challenge."))
    if p.get("results"):
        qs.append(("results", f"You state this result for {name}: \"{p['results'][:140]}\". How did you measure it, and how confident are you in that number?", ["projects", "communication"], 2,
                   "Verifies that stated results are measured, not invented."))
    return [{"category": c, "question": q, "skill_ids": s, "difficulty": d, "intent": i} for c, q, s, d, i in qs]


def resume_questions(parsed: dict[str, Any]) -> list[dict[str, Any]]:
    """Resume-level questions from skills/experience/education (resume-based interview type)."""
    qs: list[dict[str, Any]] = []
    langs, techs = parsed.get("languages") or [], parsed.get("technologies") or []
    for lang in langs[:3]:
        skill = {"Python": "lang-python", "Java": "lang-java", "JavaScript": "lang-js", "TypeScript": "lang-js", "C++": "lang-cpp"}.get(lang, "oop")
        qs.append({"category": "skills", "question": f"You list {lang}. What is a language-specific feature or pitfall in {lang} that has bitten you, and how did you handle it?",
                   "skill_ids": [skill], "difficulty": 2, "intent": "Checks listed skills are real and reflective."})
    if techs:
        qs.append({"category": "skills", "question": f"Pick the technology you are weakest at among {_join(techs, 4)} and tell me honestly what you do and do not know about it.",
                   "skill_ids": ["communication", "behavioral"], "difficulty": 1, "intent": "Rewards honesty about skill depth."})
    for e in (parsed.get("experience") or [])[:3]:
        title = (e.get("title") or "your experience")[:80]
        qs.append({"category": "experience", "question": f"In \"{title}\", what was the hardest problem you faced, and what exactly did you do about it?",
                   "skill_ids": ["behavioral", "projects"], "difficulty": 2, "intent": "STAR-style probe of listed experience."})
    qs.append({"category": "overview", "question": "Walk me through your resume in two minutes, highlighting the single project you are proudest of and why.",
               "skill_ids": ["communication", "projects"], "difficulty": 1, "intent": "Tests structure and prioritisation."})
    qs.append({"category": "gaps", "question": "Which skill on your target role's wish-list is missing from your resume, and what is your plan to close the gap?",
               "skill_ids": ["behavioral", "communication"], "difficulty": 2, "intent": "Tests self-awareness."})
    return qs


def build_question_set(parsed: dict[str, Any], projects: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Stable ids: project questions use '<project id or index>:<n>' so ids survive edits to other projects."""
    projects = projects if projects is not None else parsed.get("projects", [])
    out: list[dict[str, Any]] = []
    for pi, p in enumerate(projects):
        key = p.get("id") or f"p{pi + 1}"
        for n, q in enumerate(project_questions(p), 1):
            out.append({**q, "id": f"{key}:{n}", "type": "project", "project": p.get("name", "")})
    for n, q in enumerate(resume_questions(parsed), 1):
        out.append({**q, "id": f"resume:{n}", "type": "resume", "project": ""})
    return out
