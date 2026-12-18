"""Problem model: validation, starter-code generation, lazy hidden-test construction (expected values come from the
reference solution, which the test-suite cross-checks against a brute force and the public hand-written outputs)."""
from __future__ import annotations
import random, re, textwrap
from dataclasses import dataclass, field
from .sandbox import Spec, TestCase

SKILLS = {"ds-arrays", "ds-strings", "ds-hashing", "ds-linked-lists", "ds-stacks-queues", "ds-trees", "ds-graphs",
          "algo-sorting", "algo-binary-search", "algo-two-pointers", "algo-sliding-window", "algo-recursion-backtracking",
          "algo-dp", "algo-greedy", "complexity"}
PY_T = {"int": "int", "float": "float", "string": "str", "bool": "bool", "int[]": "List[int]", "string[]": "List[str]",
        "int[][]": "List[List[int]]", "string[][]": "List[List[str]]", "ListNode": "Optional[ListNode]",
        "TreeNode": "Optional[TreeNode]", "ListCycle": "Optional[ListNode]", "NodeIndex": "int"}
JS_T = {"int": "number", "float": "number", "string": "string", "bool": "boolean", "int[]": "number[]", "string[]": "string[]",
        "int[][]": "number[][]", "string[][]": "string[][]", "ListNode": "ListNode|null", "TreeNode": "TreeNode|null",
        "ListCycle": "ListNode|null", "NodeIndex": "number"}
DIFF = {1: "Easy", 2: "Medium", 3: "Hard"}


def camel(name: str) -> str:
    parts = name.split("_")
    return parts[0] + "".join(p.capitalize() for p in parts[1:])


@dataclass
class Problem:
    id: str
    title: str
    difficulty: int
    tags: list[str]
    skills: list[str]
    fn: str
    params: list[tuple[str, str]]
    ret: str
    compare: str
    statement: str
    constraints: list[str]
    examples: list[dict]
    hints: list[str]            # 3 progressive hints; hint 4 is `explanation` (gated)
    explanation: str
    time: str
    space: str
    ref: str
    brute: str | None
    public: list[tuple[list, object]]
    edge: list[tuple[str, list]]
    gen: object = None
    n_random: int = 12
    big: object = None
    follow_up: str = ""
    _hidden: list[TestCase] | None = field(default=None, repr=False)

    # ---- derived
    @property
    def js_fn(self) -> str:
        return camel(self.fn)

    def spec(self, language: str = "python") -> Spec:
        return Spec(self.js_fn if language == "javascript" else self.fn, [t for _, t in self.params], self.ret, self.compare)

    def starter(self, language: str) -> str:
        names = ", ".join(n for n, _ in self.params)
        if language == "python":
            lines = ["from typing import List, Optional", ""]
            special = {t for _, t in self.params} | {self.ret}
            if special & {"ListNode", "ListCycle"}:
                lines += ["# ListNode is predefined:  class ListNode:  val, next", ""]
            if "TreeNode" in special:
                lines += ["# TreeNode is predefined:  class TreeNode:  val, left, right", ""]
            sig = ", ".join(f"{n}: {PY_T[t]}" for n, t in self.params)
            lines += [f"def {self.fn}({sig}) -> {PY_T[self.ret]}:", "    # Write your solution here.", "    pass", ""]
            return "\n".join(lines)
        if language == "javascript":
            doc = ["/**"] + [f" * @param {{{JS_T[t]}}} {n}" for n, t in self.params] + [f" * @return {{{JS_T[self.ret]}}}", " */"]
            pre = []
            special = {t for _, t in self.params} | {self.ret}
            if special & {"ListNode", "ListCycle"}:
                pre.append("// ListNode is predefined: { val, next }")
            if "TreeNode" in special:
                pre.append("// TreeNode is predefined: { val, left, right }")
            return "\n".join(pre + doc + [f"function {self.js_fn}({names}) {{", "  // Write your solution here.", "}", ""])
        raise ValueError(language)

    def public_tests(self) -> list[TestCase]:
        return [TestCase(a, e, f"example {i + 1}", False) for i, (a, e) in enumerate(self.public)]

    def hidden_tests(self) -> list[TestCase]:
        """Edge cases + seeded random cases (+ one large performance case). Expected values come from the reference."""
        if self._hidden is None:
            ref = compile_fn(self.ref, self.fn)
            import copy
            cases: list[tuple[str, list]] = list(self.edge)
            rng = random.Random(f"forge:{self.id}")
            if self.gen:
                for i in range(self.n_random):
                    cases.append((f"random case {i + 1}", self.gen(rng)))
            if self.big:
                cases.append(("large input (performance)", self.big(random.Random(f"forge-big:{self.id}"))))
            hidden = []
            for label, args in cases:
                exp = ref_call(ref, self, copy.deepcopy(args))
                hidden.append(TestCase(args, exp, label, True))
            self._hidden = hidden
        return self._hidden

    def summary(self) -> dict:
        return {"id": self.id, "title": self.title, "difficulty": self.difficulty, "difficulty_label": DIFF[self.difficulty],
                "tags": self.tags, "skills": self.skills, "n_public": len(self.public)}

    def detail(self) -> dict:
        d = self.summary()
        d.update(statement=self.statement, constraints=self.constraints, examples=self.examples,
                 params=[{"name": n, "type": t} for n, t in self.params], returns=self.ret, function=self.fn,
                 function_js=self.js_fn, time_limit_note="Each test must finish within 2 seconds.", n_hints=4,
                 starter={"python": self.starter("python"), "javascript": self.starter("javascript")},
                 follow_up=self.follow_up)
        return d


def compile_fn(src: str, name: str):
    ns: dict = {}
    exec(compile(textwrap.dedent(src), f"<ref:{name}>", "exec"), _builtin_ns(ns))
    return ns[name]


def _builtin_ns(ns: dict) -> dict:
    # reference solutions may use ListNode/TreeNode helpers
    ns.update(_NODE_NS)
    return ns


class _ListNode:
    def __init__(self, val=0, next=None): self.val, self.next = val, next


class _TreeNode:
    def __init__(self, val=0, left=None, right=None): self.val, self.left, self.right = val, left, right


_NODE_NS = {"ListNode": _ListNode, "TreeNode": _TreeNode, "__name__": "ref"}


def _mk_list(vals):
    h = None
    for v in reversed(vals):
        h = _ListNode(v, h)
    return h


def _mk_tree(arr):
    if not arr or arr[0] is None:
        return None
    root = _TreeNode(arr[0]); q = [root]; i = 1; qi = 0
    while qi < len(q) and i < len(arr):
        n = q[qi]; qi += 1
        if i < len(arr) and arr[i] is not None:
            n.left = _TreeNode(arr[i]); q.append(n.left)
        i += 1
        if i < len(arr) and arr[i] is not None:
            n.right = _TreeNode(arr[i]); q.append(n.right)
        i += 1
    return root


def _arr_list(n):
    o = []
    while n:
        o.append(n.val); n = n.next
    return o


def _arr_tree(r):
    if r is None:
        return []
    out = []; q = [r]; qi = 0
    while qi < len(q):
        n = q[qi]; qi += 1
        if n is None:
            out.append(None)
        else:
            out.append(n.val); q.append(n.left); q.append(n.right)
    while out and out[-1] is None:
        out.pop()
    return out


def ref_call(fn, p: "Problem", args: list):
    """Run a trusted reference/brute function in-process with the same type marshalling as the sandbox."""
    conv = []
    nodes: list = []
    for (name, t), a in zip(p.params, args):
        if t == "ListNode":
            conv.append(_mk_list(a))
        elif t == "TreeNode":
            conv.append(_mk_tree(a))
        elif t == "ListCycle":
            ns = [_ListNode(v) for v in a["values"]]
            for i in range(len(ns) - 1):
                ns[i].next = ns[i + 1]
            if ns and 0 <= a["pos"] < len(ns):
                ns[-1].next = ns[a["pos"]]
            nodes = ns
            conv.append(ns[0] if ns else None)
        else:
            conv.append(a)
    r = fn(*conv)
    if p.ret == "ListNode":
        return _arr_list(r)
    if p.ret == "TreeNode":
        return _arr_tree(r)
    if p.ret == "NodeIndex":
        return -1 if r is None else next((i for i, n in enumerate(nodes) if n is r), -2)
    return r


_REQ = ("id", "title", "difficulty", "tags", "skills", "fn", "params", "ret", "statement", "constraints", "examples",
        "hints", "explanation", "time", "space", "ref", "public", "edge")


def build_problem(d: dict) -> Problem:
    miss = [k for k in _REQ if k not in d]
    if miss:
        raise ValueError(f"{d.get('id')}: missing {miss}")
    d = dict(d)
    d.setdefault("compare", "exact"); d.setdefault("brute", None)
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", d["id"]):
        raise ValueError("bad id " + d["id"])
    if len(d["hints"]) != 3:
        raise ValueError(d["id"] + ": exactly 3 hints required (4th is the explanation)")
    if d["difficulty"] not in (1, 2, 3) or not set(d["skills"]) <= SKILLS or not d["skills"]:
        raise ValueError(d["id"] + ": bad difficulty/skills")
    for _, t in d["params"]:
        if t not in PY_T:
            raise ValueError(d["id"] + ": unknown type " + t)
    d["examples"] = [dict(e) if isinstance(e, dict) else {"args": e[0], "output": e[1], "note": e[2] if len(e) > 2 else ""} for e in d["examples"]]
    return Problem(**d)
