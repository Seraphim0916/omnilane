"""Shared helpers for the real-workload checkers.

Every checker is a standalone program: `python3 NAME.py RESPONSE_FILE [ARG]`.
It prints exactly one JSON line `{"pass": bool, "detail": str}` and exits 0 when
it reached a verdict (pass or fail), 2 on a usage or internal error, and 3
(`unavailable: REASON` on stderr, no verdict) when it cannot run safely on this
host. Standard library only, Python 3.9 compatible.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

FENCE = re.compile(r"```[ \t]*[A-Za-z0-9_+-]*[ \t]*\n(.*?)```", re.S)
UNAVAILABLE_EXIT = 3


class CheckerUnavailable(Exception):
    """The checker cannot run safely here (for example no OS sandbox); it reached no verdict."""


def read_response(path: str) -> str:
    return Path(path).read_text(encoding="utf-8", errors="replace")


def strip_fence(text: str) -> str:
    """Return the first fenced block's body, or the stripped text without a fence."""
    match = FENCE.search(text)
    return (match.group(1) if match else text).strip()


def verdict(passed: bool, detail: str) -> int:
    print(json.dumps({"pass": bool(passed), "detail": detail}, ensure_ascii=False))
    return 0


def run(check, argv=None) -> int:
    """Call check(text, arg) -> (passed, detail) for `RESPONSE_FILE [ARG]`."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not 1 <= len(argv) <= 2:
        print("usage: CHECKER RESPONSE_FILE [ARG]", file=sys.stderr)
        return 2
    try:
        text = read_response(argv[0])
    except OSError as exc:
        print(f"cannot read response: {exc}", file=sys.stderr)
        return 2
    try:
        passed, detail = check(text, argv[1] if len(argv) == 2 else "")
    except CheckerUnavailable as exc:
        print(f"unavailable: {exc}", file=sys.stderr)
        return UNAVAILABLE_EXIT
    return verdict(passed, detail)
