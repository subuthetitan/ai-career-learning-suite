"""Skill taxonomy: exact skill ids, prerequisites and role weights."""
from __future__ import annotations

ROLES = ["software-engineer", "full-stack", "backend", "frontend",
         "data-analyst", "ai-ml", "cloud", "product-technical"]

ROLE_LABELS = {
    "software-engineer": "Software Engineer", "full-stack": "Full-Stack Developer",
    "backend": "Backend Engineer", "frontend": "Frontend Engineer",
    "data-analyst": "Data Analyst", "ai-ml": "AI/ML Engineer",
    "cloud": "Cloud/DevOps Engineer", "product-technical": "Technical Product Role",
}

# id -> (name, group, prerequisites, {role: weight}); unspecified roles default to 0.3
_W = lambda se, fs, be, fe, da, ml, cl, pt: dict(zip(ROLES, (se, fs, be, fe, da, ml, cl, pt)))  # noqa: E731

_RAW = {
    "ds-arrays": ("Arrays", "dsa", [], _W(.9, .8, .8, .7, .8, .8, .6, .4)),
    "ds-strings": ("Strings", "dsa", [], _W(.8, .7, .7, .7, .6, .6, .5, .3)),
    "ds-hashing": ("Hashing & Maps", "dsa", ["ds-arrays"], _W(.9, .8, .9, .6, .7, .7, .6, .4)),
    "ds-linked-lists": ("Linked Lists", "dsa", ["ds-arrays"], _W(.8, .5, .6, .3, .3, .4, .4, .2)),
    "ds-stacks-queues": ("Stacks & Queues", "dsa", ["ds-arrays"], _W(.8, .6, .7, .5, .4, .5, .5, .3)),
    "ds-trees": ("Trees", "dsa", ["ds-linked-lists", "algo-recursion-backtracking"], _W(.85, .6, .7, .5, .4, .6, .5, .3)),
    "ds-graphs": ("Graphs", "dsa", ["ds-trees", "ds-stacks-queues"], _W(.8, .5, .7, .3, .4, .7, .6, .3)),
    "algo-sorting": ("Sorting", "dsa", ["ds-arrays"], _W(.8, .6, .6, .5, .6, .6, .4, .3)),
    "algo-binary-search": ("Binary Search", "dsa", ["ds-arrays", "algo-sorting"], _W(.85, .6, .7, .5, .5, .6, .5, .3)),
    "algo-two-pointers": ("Two Pointers", "dsa", ["ds-arrays"], _W(.85, .6, .6, .5, .5, .5, .4, .3)),
    "algo-sliding-window": ("Sliding Window", "dsa", ["ds-arrays", "algo-two-pointers"], _W(.8, .6, .6, .5, .5, .5, .4, .3)),
    "algo-recursion-backtracking": ("Recursion & Backtracking", "dsa", [], _W(.85, .6, .6, .5, .4, .6, .4, .3)),
    "algo-dp": ("Dynamic Programming", "dsa", ["algo-recursion-backtracking"], _W(.8, .5, .6, .3, .4, .7, .4, .2)),
    "algo-greedy": ("Greedy", "dsa", ["algo-sorting"], _W(.7, .5, .5, .4, .4, .5, .4, .3)),
    "complexity": ("Complexity Analysis", "dsa", [], _W(.9, .7, .8, .6, .6, .7, .6, .4)),
    "os": ("Operating Systems", "cs", [], _W(.7, .5, .8, .3, .3, .5, .9, .3)),
    "networks": ("Computer Networks", "cs", [], _W(.6, .7, .8, .5, .3, .4, .9, .3)),
    "dbms": ("Databases (DBMS)", "cs", [], _W(.7, .8, .9, .4, .9, .6, .7, .5)),
    "oop": ("Object-Oriented Design", "cs", [], _W(.8, .7, .8, .6, .4, .5, .4, .4)),
    "system-design": ("System Design", "design", ["networks", "dbms"], _W(.7, .7, .95, .4, .4, .6, .9, .6)),
    "behavioral": ("Behavioral", "soft", [], _W(.7, .7, .7, .7, .7, .7, .7, .9)),
    "communication": ("Communication", "soft", [], _W(.7, .7, .7, .7, .8, .7, .7, .95)),
    "projects": ("Projects", "soft", [], _W(.8, .8, .8, .8, .8, .8, .8, .7)),
    "lang-python": ("Python", "lang", [], _W(.7, .6, .7, .2, .95, .95, .7, .4)),
    "lang-java": ("Java", "lang", [], _W(.6, .6, .8, .1, .3, .3, .5, .3)),
    "lang-js": ("JavaScript", "lang", [], _W(.5, .9, .5, .95, .3, .2, .4, .4)),
    "lang-cpp": ("C++", "lang", [], _W(.5, .1, .3, .05, .1, .3, .3, .1)),
}

SKILLS: dict[str, dict] = {
    sid: {"id": sid, "name": n, "group": g, "prerequisites": pre, "role_weights": rw}
    for sid, (n, g, pre, rw) in _RAW.items()
}
SKILL_IDS = list(SKILLS)

# Headline areas used by the constellation (aggregated from finer skills)
HEADLINE_AREAS = {
    "Data Structures": ["ds-arrays", "ds-strings", "ds-hashing", "ds-linked-lists", "ds-stacks-queues", "ds-trees", "ds-graphs"],
    "Algorithms": ["algo-sorting", "algo-binary-search", "algo-two-pointers", "algo-sliding-window",
                   "algo-recursion-backtracking", "algo-dp", "algo-greedy", "complexity"],
    "Operating Systems": ["os"], "Networks": ["networks"], "DBMS": ["dbms"],
    "System Design": ["system-design"],
    "Programming Languages": ["lang-python", "lang-java", "lang-js", "lang-cpp", "oop"],
    "Behavioral": ["behavioral"], "Communication": ["communication"], "Projects": ["projects"],
}


def role_weight(skill_id: str, role: str) -> float:
    s = SKILLS.get(skill_id)
    if not s:
        return 0.3
    return s["role_weights"].get(role, 0.3)


def skill_name(skill_id: str) -> str:
    return SKILLS.get(skill_id, {"name": skill_id})["name"]


def valid_skill(skill_id: str) -> bool:
    return skill_id in SKILLS
