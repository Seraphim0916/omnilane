#!/usr/bin/env python3
"""Pass when the response text equals a stored file after light normalisation. ARG: file name in expected/.

Normalisation: the first fenced block is used when present; trailing spaces and leading/trailing blank
lines are ignored; everything else must match line for line. Detail names the first differing line.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from _common import run, strip_fence  # noqa: E402


def normalise(text):
    return [line.rstrip() for line in text.strip("\n").splitlines()]


def check(text, arg):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", arg):
        return False, f"bad expected file name: {arg!r}"
    expected = normalise((HERE / "expected" / arg).read_text(encoding="utf-8"))
    got = normalise(strip_fence(text))
    if got == expected:
        return True, f"{len(expected)} lines identical"
    for number, (want, have) in enumerate(zip(expected, got), 1):
        if want != have:
            return False, f"line {number} differs: expected {want[:60]!r}, got {have[:60]!r}"
    return False, f"length differs: expected {len(expected)} lines, got {len(got)}"


if __name__ == "__main__":
    raise SystemExit(run(check))
