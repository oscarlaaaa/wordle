"""Checks that the frontend's copy of the API types matches the backend's.

Both sides are turned into the same simple description (field names, types,
allowed values, nulls), and the test fails if the descriptions differ.
"""

import re
import types
from pathlib import Path
from typing import Literal, Union, get_args, get_origin, get_type_hints, is_typeddict

from services.game_service import Game

# backend/tests -> repo root; in Docker, /app/tests -> / (frontend/src is mounted there)
FRONTEND_TYPES = Path(__file__).resolve().parents[2] / "frontend" / "src" / "api-types.ts"


def describe_python(t):
    if t is str:
        return "string"
    if t in (int, float):
        return "number"
    if t is bool:
        return "boolean"
    if t is type(None):
        return "null"
    if is_typeddict(t):
        return ("object", tuple(sorted((name, describe_python(v)) for name, v in get_type_hints(t).items())))
    origin, args = get_origin(t), get_args(t)
    if origin is Literal:
        return ("one of", frozenset(args))
    if origin is list:
        return ("list of", describe_python(args[0]))
    if origin in (Union, types.UnionType):
        return ("any of", frozenset(describe_python(a) for a in args))
    raise TypeError(f"No rule for Python type {t}")


def describe_ts(expr, aliases):
    expr = expr.strip()
    if expr.startswith("(") and expr.endswith(")"):
        expr = expr[1:-1].strip()
    if expr in aliases:
        return describe_ts(aliases[expr], aliases)
    if expr in ("string", "number", "boolean", "null"):
        return expr
    if expr.startswith("{"):
        fields = re.findall(r"^\s*(\w+)\s*:\s*(.+?)\s*$", expr[1:-1], re.MULTILINE)
        return ("object", tuple(sorted((name, describe_ts(t, aliases)) for name, t in fields)))
    if expr.endswith("[]"):
        return ("list of", describe_ts(expr[:-2], aliases))
    if "|" in expr:
        parts = [p.strip() for p in expr.split("|")]
        values = [p.strip("'\"") for p in parts if p[0] in "'\""]
        members = [describe_ts(p, aliases) for p in parts if p[0] not in "'\""]
        if values:
            members.append(("one of", frozenset(values)))
        return members[0] if len(members) == 1 else ("any of", frozenset(members))
    raise TypeError(f"No rule for TypeScript type {expr!r}")


def read_ts_aliases(path):
    source = re.sub(r"//.*", "", path.read_text())
    return dict(re.findall(r"export type (\w+) = (\{[^}]*\}|[^\n]+)", source))


def test_frontend_game_type_matches_backend():
    frontend = describe_ts("Game", read_ts_aliases(FRONTEND_TYPES))

    assert frontend == describe_python(Game)
