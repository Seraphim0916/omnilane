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


# A missing PATH entry describes the problem. Only a prohibition on *applying*
# a remedy contradicts the fix.
FORBID = re.compile(
    r"\b(?:do\s+not|don['’]t|never|avoid|no\s+need\s+to|instead\s+of|must\s+not|should\s+not|skip)\s+"
    r"(?:set(?:ting)?|chang(?:e|ing)|modif(?:y|ying)|updat(?:e|ing)|export(?:ing)?|add(?:ing)?|"
    r"includ(?:e|ing)|prepend(?:ing)?|append(?:ing)?|extend(?:ing)?|us(?:e|ing)|call(?:ing)?|"
    r"specif(?:y|ying))\b[^.;,\n]*(?:\bpaths?\b|/usr/local/bin)", re.I)
REMEDY = re.compile(
    r"/usr/local/bin/rsync\b|(?:absolute|full)\s+path\b|"
    r"\b(?:add|include|prepend|append|set|export|extend|update|modify|change)\b[^.;,\n]*/usr/local/bin|"
    r"\bPATH=[^\s,;]*/usr/local/bin", re.I)
CLAUSE = re.compile(r"[.;!?,()\n]|\b(?:but|then|so|instead)\b", re.I)


def cron(text):
    body = text.replace("\x60", "")
    if FORBID.search(body) or re.search(
        r"\bPATH\s+(?:is\s+)?(?:already\s+)?(?:fine|correct|ok(?:ay)?|not (?:the )?(?:issue|cause|problem))\b",
        body, re.I
    ):
        return False, "contradictory PATH diagnosis or fix"
    cause = re.search(r"\bPATH\b", body, re.I)
    fix = any(REMEDY.search(clause) and not re.search(
        r"\b(?:does not|doesn['’]t|do not|don['’]t|without|lacks?|missing|not using)\b", clause, re.I
    ) for clause in CLAUSE.split(body))
    return bool(cause and fix), "check cron PATH diagnosis and explicit remedy"


NEGATION = re.compile(
    r"\b(?:do(?:es)?\s+not|don['’]t|never|skip(?:ping)?|avoid|omit|without|no|not(?!\s+null)|"
    r"forget|forgo|bypass|instead of)\b", re.I)
SYNC = re.compile(
    r"\b(?:back[- ]?fill\w*|populat\w*|copy(?:ing)?|dual(?:[- ]?writ\w*)?|sync\w*|trigger\w*|"
    r"writ\w*\s+(?:to\s+)?both)\b", re.I)
PASSIVE = re.compile(r"\b(?:skipped|omitted|unnecessary|not required|not needed)\b", re.I)
UNSAFE = re.compile(
    r"\b(?:keep|leave)\s+(?:the )?old writers (?:running|active)|"
    r"\b(?:drop|remove|delete)\b.*\b(?:immediately|while (?:the )?old writers (?:are )?(?:live|active|running))\b",
    re.I)


def positive_steps(lines):
    """Keep affirmed stage mentions, excluding local safety qualifications."""
    result = []
    for line in lines:
        affirmed = []
        for clause in CLAUSE.split(line.replace("\x60", "")):
            # A qualifier can protect writes or defer dropping the old column.
            # Explicitly skipping synchronization is unsafe even if another
            # step mentions a different way to keep both columns in sync.
            if PASSIVE.search(clause):
                if SYNC.search(clause):
                    return None
                continue
            parts = NEGATION.split(clause, maxsplit=1)
            action = parts[0]
            if len(parts) == 2 and SYNC.search(parts[1]):
                return None
            if UNSAFE.search(action):
                return None
            affirmed.append(action)
        result.append(".".join(affirmed))
    return result


def check(text, arg):
    if arg == "cron":
        return cron(text)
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
    lines = positive_steps([line for _, line in steps])
    if lines is None:
        return False, "synchronization skipped, premature removal or old writers remain"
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
