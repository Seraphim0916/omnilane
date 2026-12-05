#!/usr/bin/env python3
"""Pass when the response orders every task exactly once and respects all precedence constraints.

ARG is JSON: {"items": "ABCDEFGH", "before": [["B", "C"], ...]} where each pair [x, y] means x comes before y.
Any permutation that satisfies all pairs passes; the response is the task letters in order (separators ignored).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import run  # noqa: E402


def check(text, arg):
    try:
        spec = json.loads(arg)
        items = list(spec["items"])
        pairs = [tuple(pair) for pair in spec["before"]]
    except (ValueError, KeyError, TypeError) as exc:
        return False, f"bad constraint definition: {exc}"
    letters = [ch for ch in re.sub(r"[^A-Za-z]", " ", text.upper()).split() if len(ch) == 1]
    if sorted(letters) != sorted(items):
        return False, f"expected each of {''.join(items)} exactly once, got {' '.join(letters) or 'nothing'}"
    position = {letter: index for index, letter in enumerate(letters)}
    broken = [f"{x} before {y}" for x, y in pairs if position[x] > position[y]]
    if broken:
        return False, "violated: " + "; ".join(broken)
    return True, "order satisfies all constraints: " + " ".join(letters)


if __name__ == "__main__":
    raise SystemExit(run(check))
