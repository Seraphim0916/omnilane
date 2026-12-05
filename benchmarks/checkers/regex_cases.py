#!/usr/bin/env python3
"""Score a regular expression written by the model against exhaustive ground truth. ARG selects the case.

Cases: dates. The pattern is taken from the first fenced block (or inline code, or the bare text) and must be
a single line. A sandboxed child (see `_sandbox.py`) reports, for every string YYYY-MM-DD for years 1990..2110,
months 0..13 and days 0..32 plus a list of malformed strings, whether `re.fullmatch` accepted it; the truth
is computed here, in the parent, so the child never sees it.
"""
from __future__ import annotations

import datetime
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import FENCE, run  # noqa: E402
from _sandbox import run_observed  # noqa: E402

STRINGS = ["%04d-%02d-%02d" % (y, m, d) for y in range(1990, 2111) for m in range(0, 14) for d in range(0, 33)]
STRINGS += ["2024-2-5", "2024-02-5", " 2024-02-05", "2024-02-05 ", "2024/02/05", "2024-02-05\n", "", "abcd-ef-gh",
            "20240205", "2024-02-050", "02024-02-05", "+2024-02-05", "2024-02-05T10:00"]


def truth(text):
    match = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text)
    if not match:
        return False
    year, month, day = map(int, match.groups())
    if not 2000 <= year <= 2099:
        return False
    try:
        datetime.date(year, month, day)
    except ValueError:
        return False
    return True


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
    spec = {"module": None, "cases": [{"name": "dates", "steps": [["rx", pattern, STRINGS]]}]}
    proven = run_observed({}, spec, timeout=20)
    if not proven.ok:
        return False, proven.detail + (" (catastrophic backtracking?)" if proven.detail == "timed out" else "")
    got = (proven.payload.get("observed") or {}).get("dates")
    if not (isinstance(got, list) and len(got) == 1 and isinstance(got[0], dict) and "!" in got[0]) and not (
        isinstance(got, list) and len(got) == 1 and isinstance(got[0], str) and len(got[0]) == len(STRINGS)
    ):
        return False, "harness incomplete: no verdict list"
    if isinstance(got[0], dict):
        return False, "pattern is not a valid regular expression"
    wrong = [(s, flag == "1") for s, flag in zip(STRINGS, got[0]) if (flag == "1") != truth(s)]
    if not wrong:
        return True, "matches exactly the valid dates in 2000-01-01..2099-12-31"
    first = wrong[0]
    return False, "pattern %s %r%s" % ("accepts" if first[1] else "rejects", first[0], " (+%d more)" % (len(wrong) - 1) if len(wrong) > 1 else "")


if __name__ == "__main__":
    raise SystemExit(run(check))
