"""Output comparison modes. Pure functions (unit-tested)."""
from __future__ import annotations
import json, math


def _key(v) -> str:
    return json.dumps(v, sort_keys=True, separators=(",", ":"))


def _sort_nested(v):
    return sorted((sorted(x, key=_key) if isinstance(x, list) else x for x in v), key=_key)


def _close(a, b, tol=1e-6) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=tol, abs_tol=tol)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_close(x, y, tol) for x, y in zip(a, b))
    return a == b


def _same_type_exact(a, b) -> bool:
    """Exact equality that does not conflate True with 1 (Python's True == 1)."""
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same_type_exact(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same_type_exact(a[k], b[k]) for k in a)
    return a == b


def equal(actual, expected, mode: str = "exact") -> bool:
    try:
        if mode == "exact":
            return _same_type_exact(actual, expected)
        if mode == "unordered":
            return isinstance(actual, list) and _same_type_exact(sorted(actual, key=_key), sorted(expected, key=_key))
        if mode == "unordered_nested":
            return (isinstance(actual, list) and all(isinstance(x, list) for x in actual)
                    and _same_type_exact(_sort_nested(actual), _sort_nested(expected)))
        if mode == "float":
            return _close(actual, expected)
    except Exception:
        return False
    raise ValueError(f"unknown compare mode {mode}")
