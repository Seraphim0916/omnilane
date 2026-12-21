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


# Only a sentence-ending dot splits a clause. In particular, run.sh must
# remain attached to the prohibition or recommendation that precedes it.
CLAUSE = re.compile(r"\.(?=\s|$)|[;!?,()\n]|\b(?:but|then|so)\b", re.I)
REMEDY_ABS = re.compile(r"/usr/local/bin/rsync\b|\b(?:absolute|full)\s+paths?\b", re.I)
REMEDY_PATH = re.compile(
    r"\b(?:add|include|prepend|append|set|export|extend|update|modify|change)\b[^;\n]*/usr/local/bin\b|"
    r"\bPATH=[^\s,;]*/usr/local/bin\b", re.I)
PATH_NAME = re.compile(r"\bPATH\b", re.I)
PROHIBITION = re.compile(r"\b(?:do not|don['’]t|never|must not|should not|avoid)\b", re.I)
PREFERENCE = re.compile(PROHIBITION.pattern + r"|\b(?:instead of|no need to|avoid\w*)\b", re.I)
OMISSION = re.compile(
    PREFERENCE.pattern + r"|\b(?:does not|doesn['’]t|cannot|can['’]t|without|lack\w*|miss(?:es|ing)|"
    r"omit\w*|skip\w*|fail\w* to|not)\b", re.I)


def cron(text):
    body = re.sub(r"[ \t]+", " ", text.replace("\x60", ""))
    if re.search(
        r"\bPATH\s+(?:is\s+)?(?:already\s+)?(?:fine|correct|ok(?:ay)?|not (?:the )?(?:issue|cause|problem))\b",
        body, re.I
    ):
        return False, "contradictory PATH diagnosis"
    cause = False
    proposed, forbidden = set(), set()
    for clause in CLAUSE.split(body):
        # A generic 'full path' is not a diagnosis of cron's PATH variable.
        # Mask the binary as well so banning it cannot ban a PATH edit.
        environment = REMEDY_ABS.sub("", clause)
        if PATH_NAME.search(PREFERENCE.split(environment, maxsplit=1)[0]):
            cause = True
        affirmative = OMISSION.split(clause, maxsplit=1)[0]
        if REMEDY_ABS.search(affirmative):
            proposed.add("absolute")
        if REMEDY_PATH.search(REMEDY_ABS.sub("", affirmative)):
            proposed.add("environment")
        ban = PROHIBITION.search(clause)
        if ban:
            target = clause[ban.end():]
            if REMEDY_ABS.search(target):
                forbidden.add("absolute")
            if re.search(r"\bPATH\b|/usr/local/bin\b", REMEDY_ABS.sub("", target), re.I):
                forbidden.add("environment")
    return bool(cause and proposed - forbidden), "check cron PATH diagnosis and explicit remedy"


ROW_STATE = re.compile(r"\bnot\s+(?:null|populated|copied|backfilled|synced|migrated|set|present)\b", re.I)
NEGATION = re.compile(
    r"\b(?:do(?:es)?\s+not|don['’]t|never|skip(?:ping)?|avoid|omit|without|no|not|"
    r"forget|forgo|bypass|instead of)\b", re.I)
SYNC_CORE = re.compile(
    r"\b(?:back[- ]?fill\w*|populat\w*|copy(?:ing)?|dual(?:[- ]?writ\w*)?|sync\w*|"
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
        step = line.replace("\x60", "")
        if UNSAFE.search(step):
            return None
        affirmed = []
        for clause in CLAUSE.split(step):
            # A trigger is optional when the plan supplies another mechanism.
            # A negated trigger alone cannot satisfy the synchronization stage.
            # A row-state filter neither vetoes nor proves a backfill.
            parts = NEGATION.split(ROW_STATE.sub(" ", clause), maxsplit=1)
            if len(parts) == 2 and SYNC_CORE.search(parts[1]):
                return None
            action = parts[0]
            if PASSIVE.search(clause):
                if SYNC_CORE.search(action):
                    return None
                continue
            affirmed.append(action)
        result.append(", ".join(affirmed))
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
