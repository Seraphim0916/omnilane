#!/usr/bin/env python3
"""Pass when the response holds a JSON array equal to a stored one. ARG: file name in expected/.

Numbers compare by value (4.5 equals 4.50, 3 equals 3.0); keys and order must match.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from _common import run, strip_fence  # noqa: E402


def same(left, right):
    if isinstance(left, bool) or isinstance(right, bool):
        return left is right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return abs(left - right) < 1e-9
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(same(left[key], right[key]) for key in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(same(a, b) for a, b in zip(left, right))
    return left == right


def check(text, arg):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+\.json", arg):
        return False, f"bad expected file name: {arg!r}"
    expected = json.loads((HERE / "expected" / arg).read_text(encoding="utf-8"))
    body = strip_fence(text)
    start, end = body.find("["), body.rfind("]")
    if start < 0 or end < start:
        return False, "no JSON array found"
    try:
        got = json.loads(body[start:end + 1])
    except ValueError as exc:
        return False, f"invalid JSON: {exc}"
    if same(got, expected):
        return True, f"{len(expected)} records match"
    return False, "JSON differs from the expected records"


if __name__ == "__main__":
    raise SystemExit(run(check))
