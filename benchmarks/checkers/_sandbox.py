"""Run model-written Python in a narrow, best-effort sandbox.

This is not an OS sandbox. The responses come from a vendor CLI that ran in
read-only `advise` mode, and the snippets are tiny. Defence in depth: an AST
screen rejects imports outside an allowlist, dunder access and dynamic-code
builtins; the child runs under `python -I` with a scrubbed environment, an
empty temporary directory, a CPU limit, no file-write quota and a wall-clock
timeout.
"""
from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FENCE = re.compile(r"```[ \t]*(?:python|py|python3)?[ \t]*\n(.*?)```", re.S | re.I)
BLOCKED_NAMES = {
    "exec", "eval", "compile", "open", "input", "breakpoint", "globals", "locals",
    "vars", "getattr", "setattr", "delattr", "help", "exit", "quit", "memoryview",
}
ALLOWED_DUNDER_ATTRS = {"__init__"}


class Rejected(Exception):
    """The snippet failed the safety screen; it is never executed."""


def extract_code(text: str) -> str:
    match = FENCE.search(text)
    return (match.group(1) if match else text).strip("\n") + "\n"


def screen(code: str, allowed_imports) -> ast.AST:
    """Parse code and raise Rejected (or SyntaxError) before anything runs."""
    tree = ast.parse(code)
    allowed = set(allowed_imports)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] not in allowed:
                    raise Rejected(f"import not allowed: {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            if node.level or (node.module or "").split(".")[0] not in allowed:
                raise Rejected(f"import not allowed: {node.module}")
        elif isinstance(node, ast.Name):
            if node.id in BLOCKED_NAMES or (node.id.startswith("__") and node.id != "__name__"):
                raise Rejected(f"name not allowed: {node.id}")
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__") and node.attr not in ALLOWED_DUNDER_ATTRS:
                raise Rejected(f"attribute not allowed: {node.attr}")
    return tree


def _limits(cpu_seconds: int):
    def apply():
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))

    return apply


def run_python(files, argv, timeout: int = 10):
    """Write `files` into a fresh temp dir and run `python -I -B ARGV` there.

    Returns (returncode, stdout, stderr, timed_out). A timeout returns code -1.
    """
    with tempfile.TemporaryDirectory(prefix="omnilane-checker-") as directory:
        base = Path(directory)
        for name, content in files.items():
            (base / name).write_text(content, encoding="utf-8")
        # HOME points at the empty temp dir so the child never sees the real one.
        env = {"PATH": "/usr/bin:/bin", "HOME": str(base), "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8"}
        try:
            result = subprocess.run(
                [sys.executable, "-I", "-B"] + list(argv),
                cwd=str(base),
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=timeout,
                check=False,
                preexec_fn=_limits(timeout) if os.name == "posix" else None,
            )
        except subprocess.TimeoutExpired:
            return -1, "", "timed out", True
        return (
            result.returncode,
            result.stdout.decode("utf-8", "replace"),
            result.stderr.decode("utf-8", "replace"),
            False,
        )


def last_line(text: str, limit: int = 160) -> str:
    lines = [line for line in text.strip().splitlines() if line.strip()]
    return (lines[-1] if lines else "")[:limit]
