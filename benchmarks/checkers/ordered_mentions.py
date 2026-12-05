#!/usr/bin/env python3
"""Pass when a numbered plan mentions the required stages in a sensible order.

ARG is a JSON object: {"steps": N, "first": REGEX, "last": REGEX, "stages": [REGEX, ...]}.
The response must hold exactly N numbered steps; step 1 must match `first`, step N
must match `last`, and the first step that mentions each stage regex must not come
before the first step of the previous stage (stages may share a step). This accepts
different but valid ways of splitting a plan (for example a trigger-based sync that
merges "backfill" and "dual write" into one step), unlike numbered_steps.py, which
fixes which step holds which stage.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import run  # noqa: E402

STEP = re.compile(r"^\s*(?:\*\*)?(\d+)[.)](?:\*\*)?\s+(.+)$", re.M)


def check(text, arg):
    try:
        spec = json.loads(arg)
        total = int(spec["steps"])
        first = re.compile(spec["first"], re.I)
        last = re.compile(spec["last"], re.I)
        stages = [re.compile(item, re.I) for item in spec["stages"]]
    except (ValueError, KeyError, TypeError, re.error) as exc:
        return False, f"bad stage definition: {exc}"
    steps = STEP.findall(text)
    if [int(number) for number, _ in steps] != list(range(1, total + 1)):
        return False, f"expected {total} numbered steps, found {len(steps)}"
    lines = [line for _, line in steps]
    if not first.search(lines[0]):
        return False, "step 1 does not start the plan as required"
    if not last.search(lines[-1]):
        return False, f"step {total} does not finish the plan as required"
    previous = 0
    for number, pattern in enumerate(stages, 1):
        found = next((index for index, line in enumerate(lines) if pattern.search(line)), None)
        if found is None:
            return False, f"stage {number} is never mentioned"
        if found < previous:
            return False, f"stage {number} first appears at step {found + 1}, before an earlier stage"
        previous = found
    return True, f"{total} steps cover all stages in order"


if __name__ == "__main__":
    raise SystemExit(run(check))
