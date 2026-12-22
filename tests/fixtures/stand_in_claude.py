#!/usr/bin/env python3
"""Offline stand-in for the claude CLI: same flags and output shapes, no network."""
import json, os, re, sys
a = sys.argv[1:]
if a and a[0] in ("--version", "-v"):
    print("2.1.400 (Claude Code)"); sys.exit(0)
if a[:2] == ["auth", "status"]:
    print(json.dumps({"loggedIn": True})); sys.exit(0)
def opt(name, d=None):
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else d
model, fmt = opt("--model", "claude-sonnet-5-5"), opt("--output-format", "text")
text = a[a.index("--") + 1] if "--" in a else ""
if not text and "-p" in a and a.index("-p") + 1 < len(a) and not a[a.index("-p") + 1].startswith("--"):
    text = a[a.index("-p") + 1]
if not text and not sys.stdin.isatty():
    text = sys.stdin.read()
t = re.search(r"\b([A-Z]+_SELECTOR_OK)\b", text)
s = re.search(r"(\d+)\s*(?:\+|plus)\s*(\d+)", text)
answer = t.group(1) if t else str(int(s.group(1)) + int(s.group(2))) if s else "This project is a small demo with one README."
r = {"type": "result", "subtype": "success", "is_error": False, "result": answer,
     "session_id": "00000000-0000-4000-8000-000000000001", "modelUsage": {model: {"inputTokens": 1, "outputTokens": 1}}}
if fmt == "stream-json":
    print(json.dumps({"type": "system", "subtype": "init", "model": model}))
    print(json.dumps({"type": "assistant", "message": {"model": model, "content": [{"type": "text", "text": answer}]}}))
    print(json.dumps(r))
elif fmt == "json":
    print(json.dumps(r))
else:
    print(answer)
