#!/usr/bin/env python3
"""Split `claude -p --output-format json` into answer text and kept raw JSON.

usage: claude_json_output.py OUTPUT_TMP RAW_JSON

When OUTPUT_TMP holds one JSON object whose `result` is a string, the raw bytes
move to RAW_JSON (0600) and OUTPUT_TMP becomes `result` plus one newline, which
is what `--output-format text` prints. Any other content is left untouched, so
an unexpected CLI message still reaches out.txt byte for byte.
"""
import json
import os
import sys
from pathlib import Path


def split(output: Path, raw: Path) -> bool:
    data = output.read_bytes()
    try:
        response = json.loads(data)
    except ValueError:
        return False
    if not isinstance(response, dict) or not isinstance(response.get("result"), str):
        return False
    fd = os.open(raw, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
    tmp = output.with_name(output.name + ".text")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        stream.write(response["result"] + "\n")
    os.replace(tmp, output)
    return True


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(2)
    split(Path(sys.argv[1]), Path(sys.argv[2]))
