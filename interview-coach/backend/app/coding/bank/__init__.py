"""Original problem bank. Each module exposes PROBLEMS (list of dicts). `load_all()` validates and returns Problem objects."""
from __future__ import annotations
from ..models import Problem, build_problem


def load_all() -> list[Problem]:
    from . import p_arrays, p_windows, p_linear, p_trees_graphs, p_recursion_dp
    out: list[Problem] = []
    for mod in (p_arrays, p_windows, p_linear, p_trees_graphs, p_recursion_dp):
        out.extend(build_problem(d) for d in mod.PROBLEMS)
    ids = [p.id for p in out]
    assert len(ids) == len(set(ids)), "duplicate problem ids"
    return out
