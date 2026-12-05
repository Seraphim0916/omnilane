#!/usr/bin/env python3
"""Pass when the response is a numbered list whose steps match ordered stages.

ARG is a JSON list of groups; each group is a list of case-insensitive regexes.
Groups must appear in order; the steps inside one group may appear in any order
(a legitimate plan can swap two adjacent stages). The number of numbered lines
must equal the total number of patterns.
"""
from __future__ import annotations

import itertools
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import run  # noqa: E402

STEP = re.compile(r"^\s*(?:\*\*)?(\d+)[.)](?:\*\*)?\s+(.+)$", re.M)


def check(text, arg):
    try:
        groups = json.loads(arg)
        patterns = [[re.compile(item, re.I) for item in group] for group in groups]
    except (ValueError, TypeError, re.error) as exc:
        return False, f"bad stage definition: {exc}"
    total = sum(len(group) for group in patterns)
    steps = STEP.findall(text)
    if [int(number) for number, _ in steps] != list(range(1, total + 1)):
        return False, f"expected {total} numbered steps, found {len(steps)}"
    lines = [line for _, line in steps]
    position = 0
    for index, group in enumerate(patterns, 1):
        window = lines[position:position + len(group)]
        ok = any(
            all(pattern.search(line) for pattern, line in zip(order, window))
            for order in itertools.permutations(group)
        )
        if not ok:
            return False, f"stage {index} not found at steps {position + 1}-{position + len(group)}"
        position += len(group)
    return True, f"{total} steps follow the expected order"


if __name__ == "__main__":
    raise SystemExit(run(check))
