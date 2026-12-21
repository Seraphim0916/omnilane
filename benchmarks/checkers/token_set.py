#!/usr/bin/env python3
"""Pass when the response names exactly the expected set. ARG: comma-separated expected tokens.

Tokens are compared case-insensitively. Backticks, quotes and sentence
punctuation around a token are ignored, and a few filler words are dropped so
"Lines 3 and 9" still counts as {3, 9}.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import run  # noqa: E402

FILLER = {
    "line", "lines", "and", "the", "are", "is", "defect", "defects", "directive", "directives",
    "problem", "problems", "issue", "issues", "bug", "bugs", "a", "an", "of", "in", "on", "at",
}


def _words(text):
    found = []
    for raw in re.split(r"[\s,;]+", text.replace("`", " ")):
        word = raw.strip(".:()[]{}\"'*-")
        if word and re.fullmatch(r"[A-Za-z0-9_.-]+", word) and word.lower() not in FILLER:
            found.append(word.lower())
    return found


def tokens(text):
    return set(_words(text))


def check(text, arg):
    expected = {item.strip().lower() for item in arg.split(",") if item.strip()}
    if not expected:
        return False, "no expected tokens configured"
    words = _words(text)
    got = set(words)
    if len(words) != len(got):
        return False, "duplicate answer token"
    if got == expected:
        return True, "exact match: " + ", ".join(sorted(expected))
    missing = sorted(expected - got)
    extra = sorted(got - expected)
    return False, f"missing={missing} extra={extra}"


if __name__ == "__main__":
    raise SystemExit(run(check))
