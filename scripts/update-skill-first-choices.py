#!/usr/bin/env python3
"""Refresh the skill's shipped first choices from routing.yaml."""

import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- BEGIN GENERATED FIRST CHOICES -->"
END = "<!-- END GENERATED FIRST CHOICES -->"


def render(routing):
    rows = ["| Lane | Shipped first choice |", "|---|---|"]
    for line in routing.splitlines():
        match = re.fullmatch(r"([a-z][a-z0-9-]*):\s*(.+)", line.split("#", 1)[0].rstrip())
        if match:
            lane, chain = match.groups()
            choice = " ".join(chain.split("|", 1)[0].split())
            rows.append(f"| `{lane}` | `{choice}` |")
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the generated block is stale")
    args = parser.parse_args()
    entry = ROOT / "skills/omnilane/SKILL.md"
    skill = entry.read_text(encoding="utf-8")
    if skill.count(START) != 1 or skill.count(END) != 1:
        parser.error("expected one generated first-choice block")
    before, _, block = skill.partition(START)
    if END not in block:
        parser.error("generated block markers are out of order")
    _, _, after = block.partition(END)
    routing = (ROOT / "routing.yaml").read_text(encoding="utf-8")
    updated = f"{before}{START}\n{render(routing)}\n{END}{after}"
    if len(updated.encode("utf-8")) > 24_000:
        parser.error("updated SKILL.md exceeds 24,000 UTF-8 bytes")
    if args.check:
        if updated != skill:
            parser.error("first-choice table is stale; run scripts/update-skill-first-choices.py")
    elif updated != skill:
        entry.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
