#!/usr/bin/env python3
"""Offline stand-in for the codex CLI: same flags and output shapes, no network."""
import json, os, pathlib, re, sys, time, uuid
a = sys.argv[1:]
if a and a[0] in ("--version", "-V"):
    print("codex-cli 0.160.0"); sys.exit(0)
if a[:2] == ["login", "status"]:
    print("Logged in using ChatGPT"); sys.exit(0)
if a and a[0] in ("features", "debug", "--help", "help"):
    print("Codex CLI"); sys.exit(0)
def opt(name, d=None):
    return a[a.index(name) + 1] if name in a else d
model = opt("-m", "gpt-6.2-sol")
text = a[-1] if a and a[-1] != "-" else ""
if "-" in a or not re.search(r"[A-Z]+_SELECTOR_OK|\d+", text):
    if not sys.stdin.isatty():
        text = sys.stdin.read() or text
t = re.search(r"\b([A-Z]+_SELECTOR_OK)\b", text)
s = re.search(r"(\d+)\s*(?:\+|plus)\s*(\d+)", text)
answer = t.group(1) if t else str(int(s.group(1)) + int(s.group(2))) if s else "This project is a small demo with one README."
effort = next((x.split("=", 1)[1].strip('"') for x in a if x.startswith("model_reasoning_effort=")), None)
tid = str(uuid.uuid4())
d = pathlib.Path(os.environ.get("CODEX_HOME") or pathlib.Path.home() / ".codex") / "sessions" / time.strftime("%Y/%m/%d")
d.mkdir(parents=True, exist_ok=True)
(d / f"rollout-{time.strftime('%Y-%m-%dT%H-%M-%S')}-{tid}.jsonl").write_text(
    json.dumps({"type": "session_meta", "payload": {"id": tid}}) + "\n"
    + json.dumps({"type": "turn_context", "payload": {"model": model, "effort": effort}}) + "\n")
print(json.dumps({"type": "thread.started", "thread_id": tid}))
print(json.dumps({"type": "turn.started"}))
print(json.dumps({"type": "item.completed", "item": {"id": "item_0", "type": "agent_message", "text": answer}}))
print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}}))
if opt("-o"):
    pathlib.Path(opt("-o")).write_text(answer)
