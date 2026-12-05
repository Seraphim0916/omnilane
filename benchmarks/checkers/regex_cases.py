#!/usr/bin/env python3
"""Score a regular expression written by the model against exhaustive ground truth. ARG selects the case.

Cases: dates. The pattern is taken from the first fenced block (or inline code, or the bare text), must be
a single line, and is tried with re.fullmatch inside the OS sandbox of `_sandbox.py` over every string
YYYY-MM-DD for years 1990..2110, months 0..13 and days 0..32, plus a list of malformed strings.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import FENCE, run  # noqa: E402
from _sandbox import run_cases  # noqa: E402

DATES_HARNESS = """
import datetime, os, re, sys
sys.path.insert(0, os.getcwd())
from omnilane_harness import case, finish
pattern = open("pattern.txt", encoding="utf-8").read()
rx = re.compile(pattern)
def truth(text):
    m = re.fullmatch(r"(\\d{4})-(\\d{2})-(\\d{2})", text)
    if not m:
        return False
    y, mo, d = map(int, m.groups())
    if not 2000 <= y <= 2099:
        return False
    try:
        datetime.date(y, mo, d)
    except ValueError:
        return False
    return True
cases = ["%04d-%02d-%02d" % (y, m, d) for y in range(1990, 2111) for m in range(0, 14) for d in range(0, 33)]
cases += ["2024-2-5", "2024-02-5", " 2024-02-05", "2024-02-05 ", "2024/02/05", "2024-02-05\\n", "", "abcd-ef-gh", "20240205", "2024-02-050", "02024-02-05", "+2024-02-05", "2024-02-05T10:00"]


@case("dates")
def _():
    bad = []
    for text in cases:
        got = rx.fullmatch(text) is not None
        if got != truth(text):
            bad.append((text, got))
            if len(bad) >= 3:
                break
    if bad:
        raise AssertionError("pattern %s %r" % ("accepts" if bad[0][1] else "rejects", bad[0][0]) + (" (+%d more)" % (len(bad) - 1) if len(bad) > 1 else ""))


finish()
"""


def extract_pattern(text):
    match = FENCE.search(text)
    if match:
        body = match.group(1)
    else:
        inline = re.search(r"`([^`\n]+)`", text)
        body = inline.group(1) if inline else text
    lines = [line for line in body.strip("\n").splitlines() if line.strip()]
    return lines[0] if len(lines) == 1 else None


def check(text, arg):
    if arg != "dates":
        return False, f"unknown case: {arg!r}"
    pattern = extract_pattern(text)
    if pattern is None or len(pattern) > 400:
        return False, "no single-line pattern found"
    passed, detail = run_cases({"pattern.txt": pattern}, DATES_HARNESS, timeout=20)
    if passed:
        return True, "matches exactly the valid dates in 2000-01-01..2099-12-31"
    return False, detail + (" (catastrophic backtracking?)" if detail == "timed out" else "")


if __name__ == "__main__":
    raise SystemExit(run(check))
