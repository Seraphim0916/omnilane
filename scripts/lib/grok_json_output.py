#!/usr/bin/env python3
"""Split `grok -p --output-format json` into answer text and kept raw JSON.

usage: grok_json_output.py OUTPUT_TMP RAW_JSON RC

Grok's json `text` is "the run's text as plain output prints it". Plain output
ends with one newline only when the run completes; a failed run (`type: error`,
non-zero exit) streams whatever it had and stops there. So:

- a JSON object without `type: error` whose `text` is a string, from a run that
  exited 0, becomes `text` plus one newline;
- an error object becomes its partial `text` (or nothing) with no newline;
- any other content is left untouched, so an unexpected CLI message still
  reaches out.txt byte for byte.

When the content splits, the raw bytes move to RAW_JSON (0600). Otherwise a
RAW_JSON left by an earlier attempt is removed so it never describes a
different answer than out.txt; the runner also removes it before each attempt,
so a crash here leaves none.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def text_of(response, rc: int) -> str | None:
    if not isinstance(response, dict):
        return None
    if response.get("type") == "error":
        text = response.get("text")
        return text if isinstance(text, str) else ""
    text = response.get("text")
    if not isinstance(text, str):
        return None
    return text + "\n" if rc == 0 else text


def split(output: Path, raw: Path, rc: int) -> bool:
    data = output.read_bytes()
    try:
        response = json.loads(data)
    except ValueError:
        response = None
    text = text_of(response, rc)
    if text is None:
        try:
            raw.unlink()
        except FileNotFoundError:
            pass
        return False
    # The text goes first: if it cannot be written, no object is kept for a
    # judgment that would not match out.txt (the runner removed the old one).
    tmp = output.with_name(output.name + ".text")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
        fd = os.open(raw, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.replace(tmp, output)
    except BaseException:
        tmp.unlink(missing_ok=True)  # leave no half-written text behind
        raise
    return True


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(2)
    split(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
