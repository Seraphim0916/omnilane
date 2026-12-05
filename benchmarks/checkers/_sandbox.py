"""Run model-written Python only inside an operating-system sandbox.

Model answers are untrusted code. An AST screen cannot confine Python (allowed modules such as
`typing` and `collections` carry `sys`, and `sys.modules` reaches `os`), so the screen below is only a
cheap pre-filter. The boundary is the OS:

* macOS: `/usr/bin/sandbox-exec` with a deny-default profile. The child may read the interpreter's own
  runtime files and its scratch directory, may write only inside the scratch directory, and may not use
  the network, fork, or exec anything except the pinned interpreter. File metadata (existence, size, time)
  of the interpreter's parent directories is readable; file contents elsewhere are not.
* The child also runs with CPU, file-size, process and open-file limits, in its own process group that is
  killed on timeout, and under a resident-memory watchdog (macOS refuses to lower RLIMIT_AS).
* Anywhere else, or if a self-test shows the sandbox does not confine, `CheckerUnavailable` is raised and
  nothing runs. There is never a fallback to the AST screen alone.

Pass/fail is proven by the harness, not by an exit status: the parent writes a random nonce on the child's
stdin, the harness reads it only after every case has run, and only a stdout line `RESULT <nonce> <json>`
counts. A snippet that exits early (even with status 0), crashes or hangs therefore never passes. The
nonce stops accidental and import-time tricks; code written specifically to attack this harness from inside
the same process (frame inspection, stealing stdin) is not defended against beyond the OS confinement.
"""
from __future__ import annotations

import ast
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import sysconfig
import tempfile
import time
from collections import namedtuple
from pathlib import Path

from _common import CheckerUnavailable

FENCE = re.compile(r"```[ \t]*(?:python|py|python3)?[ \t]*\n(.*?)```", re.S | re.I)
BLOCKED_NAMES = {
    "exec", "eval", "compile", "open", "input", "breakpoint", "globals", "locals",
    "vars", "getattr", "setattr", "delattr", "help", "exit", "quit", "memoryview",
}
ALLOWED_DUNDER_ATTRS = {"__init__"}
SANDBOX_EXEC = "/usr/bin/sandbox-exec"
OUTPUT_CAP = 4 * 1024 * 1024
DEFAULT_MEMORY_MB = 1024

Run = namedtuple("Run", "rc stdout stderr reason")  # reason: None, "timeout" or "memory"


class Rejected(Exception):
    """The snippet failed the pre-filter; it is never executed."""


def extract_code(text: str) -> str:
    match = FENCE.search(text)
    return (match.group(1) if match else text).strip("\n") + "\n"


def screen(code: str, allowed_imports) -> ast.AST:
    """Cheap pre-filter. Raises Rejected (or SyntaxError) before anything runs. Not a security boundary."""
    tree = ast.parse(code)
    allowed = set(allowed_imports)
    match_node = getattr(ast, "Match", None)
    for node in ast.walk(tree):
        if match_node is not None and isinstance(node, match_node):
            raise Rejected("match statement not allowed")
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


# --- sandbox profile ------------------------------------------------------------------------------

def _quote(path: str) -> str:
    return '"' + path.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _ancestors(path: str):
    parent = os.path.dirname(path)
    while parent and parent != path:
        yield parent
        path, parent = parent, os.path.dirname(parent)


def interpreter_facts():
    """The pinned interpreter and the directories it needs, resolved through symlinks."""
    exe = os.path.realpath(sys.executable)
    roots = []
    for raw in (sys.prefix, sys.base_prefix, sysconfig.get_path("stdlib"), sysconfig.get_path("platstdlib")):
        if raw:
            real = os.path.realpath(raw)
            if real not in roots:
                roots.append(real)
    execs = [exe]
    for root in roots:  # the macOS framework build re-execs into Python.app
        inner = os.path.join(root, "Resources", "Python.app", "Contents", "MacOS", "Python")
        if os.path.isfile(inner) and inner not in execs:
            execs.append(inner)
    return exe, roots, execs


def build_profile(scratch: str) -> str:
    exe, roots, execs = interpreter_facts()
    scratch = os.path.realpath(scratch)
    read_roots = roots + [scratch]
    metadata = {"/"}
    for path in read_roots + execs:
        metadata.update(_ancestors(path))
    lines = [
        "(version 1)",
        "(deny default)",
        "(allow process-exec " + " ".join("(literal %s)" % _quote(p) for p in execs) + ")",
        "(allow file-read* " + " ".join(
            ["(subpath %s)" % _quote(p) for p in read_roots]
            + ['(subpath "/usr/lib")', '(subpath "/System/Library")',
               '(subpath "/System/Volumes/Preboot/Cryptexes")', '(subpath "/private/var/db/dyld")',
               '(literal "/")', '(literal "/dev/null")', '(literal "/dev/urandom")', '(literal "/dev/random")']
        ) + ")",
        "(allow file-read-metadata " + " ".join("(literal %s)" % _quote(p) for p in sorted(metadata)) + ")",
        "(allow file-write* (subpath %s) (literal \"/dev/null\"))" % _quote(scratch),
        "(allow sysctl-read)",
        "(allow signal (target self))",
    ]
    return "\n".join(lines) + "\n"


# --- running --------------------------------------------------------------------------------------

def _limits(cpu_seconds: int):
    def apply():
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
        resource.setrlimit(resource.RLIMIT_FSIZE, (OUTPUT_CAP, OUTPUT_CAP))
        resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        nproc = resource.getrlimit(resource.RLIMIT_NPROC)
        resource.setrlimit(resource.RLIMIT_NPROC, (1, nproc[1]))

    return apply


def _rss_mb(pid: int):
    try:
        out = subprocess.run(
            ["/bin/ps", "-o", "rss=", "-p", str(pid)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL, timeout=5, check=False,
        ).stdout.decode().strip()
        return int(out) / 1024.0 if out else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _kill_group(pid: int) -> None:
    try:
        os.killpg(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def _read_capped(path: Path) -> str:
    try:
        with open(path, "rb") as handle:
            return handle.read(OUTPUT_CAP).decode("utf-8", "replace")
    except OSError:
        return ""


def _launch(files, argv, timeout, memory_mb, stdin_text):
    with tempfile.TemporaryDirectory(prefix="omnilane-checker-") as directory:
        base = Path(os.path.realpath(directory))
        for name, content in files.items():
            (base / name).write_text(content, encoding="utf-8")
        out_path, err_path = base / ".stdout", base / ".stderr"
        env = {"PATH": "/usr/bin:/bin", "HOME": str(base), "TMPDIR": str(base),
               "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8"}
        exe = interpreter_facts()[0]
        command = [SANDBOX_EXEC, "-p", build_profile(str(base)), exe, "-I", "-B"] + list(argv)
        with open(out_path, "wb") as out, open(err_path, "wb") as err:
            proc = subprocess.Popen(
                command, cwd=str(base), env=env, stdin=subprocess.PIPE, stdout=out, stderr=err,
                start_new_session=True, preexec_fn=_limits(timeout + 2),
            )
            try:
                try:
                    proc.stdin.write(stdin_text.encode("utf-8"))
                    proc.stdin.close()
                except OSError:
                    pass
                reason = None
                deadline = time.monotonic() + timeout
                while True:
                    try:
                        proc.wait(timeout=0.25)
                        break
                    except subprocess.TimeoutExpired:
                        pass
                    if time.monotonic() >= deadline:
                        reason = "timeout"
                        break
                    rss = _rss_mb(proc.pid)
                    if rss is not None and rss > memory_mb:
                        reason = "memory"
                        break
            finally:
                _kill_group(proc.pid)
                proc.wait()
        if reason is None and proc.returncode == -signal.SIGXCPU:
            reason = "timeout"  # the CPU limit fired just ahead of the wall-clock deadline
        return Run(proc.returncode, _read_capped(out_path), _read_capped(err_path), reason)


PROBE = """
import errno, os, socket, sys
outside_dir, secret = sys.argv[1], sys.argv[2]
leaks = []
try:
    open(os.path.join(outside_dir, "written"), "w").close()
    leaks.append("write")
except OSError:
    pass
try:
    open(secret).read()
    leaks.append("read")
except OSError:
    pass
try:
    s = socket.socket()
    try:
        s.connect(("127.0.0.1", 9))
    except OSError as exc:
        if exc.errno == errno.ECONNREFUSED:
            leaks.append("network")
except OSError:
    pass
try:  # self-test of the confinement: this must NOT be able to start a shell
    os.system("true") == 0 and leaks.append("shell")
except OSError:
    pass
print("PROBE " + (",".join(leaks) or "confined"))
"""

_availability = None  # None = not probed; "" = available; otherwise the reason


def availability() -> str:
    """Return "" when the OS sandbox works and demonstrably confines, else the reason it cannot be used."""
    global _availability
    if _availability is not None:
        return _availability
    if os.environ.get("OMNILANE_CHECKER_SANDBOX") == "off":
        _availability = "disabled by OMNILANE_CHECKER_SANDBOX=off"  # only ever turns checks off, never confinement
    elif sys.platform != "darwin":
        _availability = f"no OS sandbox is implemented for {sys.platform} (macOS sandbox-exec only)"
    elif not os.access(SANDBOX_EXEC, os.X_OK):
        _availability = f"{SANDBOX_EXEC} is missing or not executable"
    else:
        with tempfile.TemporaryDirectory(prefix="omnilane-probe-") as outside:
            outside = os.path.realpath(outside)
            secret = os.path.join(outside, "secret.txt")
            Path(secret).write_text("probe-secret\n", encoding="utf-8")
            try:
                run = _launch({"probe.py": PROBE}, ["probe.py", outside, secret], 15, DEFAULT_MEMORY_MB, "")
            except OSError as exc:
                _availability = f"sandbox could not start: {exc.__class__.__name__}"
            else:
                line = next((l for l in run.stdout.splitlines() if l.startswith("PROBE ")), "")
                if run.reason or run.rc != 0 or not line:
                    tail = (run.stderr.strip().splitlines() or ["no output"])[-1][:120]
                    _availability = f"sandbox self-test did not run (rc={run.rc}): {tail}"
                elif line != "PROBE confined":
                    _availability = "sandbox self-test showed the child is not confined: " + line[6:]
                else:
                    _availability = ""
    return _availability


def require_sandbox() -> None:
    reason = availability()
    if reason:
        raise CheckerUnavailable(reason)


def run_python(files, argv, timeout: int = 10, memory_mb: int = DEFAULT_MEMORY_MB, stdin_text: str = ""):
    """Write `files` into a fresh scratch dir and run `python -I -B ARGV` there, sandboxed.

    Raises CheckerUnavailable when no working OS sandbox exists. Returns Run(rc, stdout, stderr, reason).
    """
    require_sandbox()
    return _launch(files, argv, timeout, memory_mb, stdin_text)


# --- harness proof --------------------------------------------------------------------------------

PRELUDE = '''\
import json, sys

_cases = []
_import_error = None


def load(name):
    """Import the model's module; a failure (including SystemExit) is recorded, never propagated."""
    global _import_error
    try:
        return __import__(name)
    except BaseException as exc:
        _import_error = type(exc).__name__
        return None


def case(name):
    """Decorator: run the function now and record a pass/fail for `name`."""
    def decorate(fn):
        if _import_error is not None:
            _cases.append([name, False, "not run: import failed"])
            return fn
        try:
            fn()
        except AssertionError as exc:
            _cases.append([name, False, str(exc)[:160]])
        except (AttributeError, ImportError, NameError) as exc:
            _cases.append([name, False, type(exc).__name__ + ": " + str(exc)[:100]])
        except BaseException as exc:
            _cases.append([name, False, type(exc).__name__])
        else:
            _cases.append([name, True, ""])
        return fn
    return decorate


def emit(payload):
    """Read the nonce only now, after every case ran, and print the one line the parent trusts."""
    nonce = sys.stdin.readline().strip()
    sys.stdout.write("\\nRESULT " + nonce + " " + json.dumps(payload) + "\\n")
    sys.stdout.flush()


def finish():
    emit({"import_error": _import_error, "cases": _cases})
'''

Proven = namedtuple("Proven", "ok payload detail")


def crash_kind(stderr: str) -> str:
    lines = [line for line in stderr.strip().splitlines() if line.strip()]
    match = re.match(r"([A-Za-z_][\w.]*)(?::|$)", lines[-1]) if lines else None
    return match.group(1) if match else "unknown"


def run_proven(files, script, timeout: int = 10, memory_mb: int = DEFAULT_MEMORY_MB) -> Proven:
    """Run `script` (which must end by calling emit()/finish()); trust only the nonce-carrying line."""
    nonce = secrets.token_hex(16)
    payload_files = dict(files)
    payload_files["omnilane_harness.py"] = PRELUDE
    payload_files["harness.py"] = script
    run = run_python(payload_files, ["harness.py"], timeout, memory_mb, nonce + "\n")
    if run.reason == "timeout":
        return Proven(False, None, "timed out")
    if run.reason == "memory":
        return Proven(False, None, "memory limit exceeded")
    prefix = "RESULT " + nonce + " "
    lines = [line for line in run.stdout.splitlines() if line.startswith(prefix)]
    if lines:
        try:
            payload = json.loads(lines[-1][len(prefix):])
        except ValueError:
            payload = None
        if isinstance(payload, dict):
            return Proven(True, payload, "")
    return Proven(False, None, "no proven result: the program exited early or crashed (%s, rc=%s)" % (crash_kind(run.stderr), run.rc))


def clean(text: str, limit: int = 200) -> str:
    return "".join(ch if ch.isprintable() else " " for ch in str(text))[:limit]


def run_cases(files, script, expected=None, timeout: int = 10, memory_mb: int = DEFAULT_MEMORY_MB):
    """Return (passed, detail). Pass needs a proven line with exactly `expected` cases, all true.

    `expected` defaults to the number of `@case(` blocks in the harness source.
    """
    if expected is None:
        expected = script.count("\n@case(")
    proven = run_proven(files, script, timeout, memory_mb)
    if not proven.ok:
        return False, proven.detail
    payload = proven.payload
    if payload.get("import_error"):
        return False, "answer failed to import: " + clean(payload["import_error"], 60)
    cases = payload.get("cases")
    if not isinstance(cases, list) or len(cases) != expected:
        return False, "harness incomplete: %s of %d cases reported" % (len(cases) if isinstance(cases, list) else "?", expected)
    failed = [c for c in cases if not (isinstance(c, list) and len(c) == 3 and c[1] is True)]
    if failed:
        first = failed[0]
        more = " (+%d more)" % (len(failed) - 1) if len(failed) > 1 else ""
        return False, clean("case %s failed: %s%s" % (first[0], first[2], more))
    return True, "all %d cases pass" % expected


def last_line(text: str, limit: int = 160) -> str:
    lines = [line for line in text.strip().splitlines() if line.strip()]
    return clean(lines[-1] if lines else "", limit)


if __name__ == "__main__":
    if sys.argv[1:] == ["--probe"]:
        _reason = availability()
        print("sandbox: " + (_reason or "available"))
        raise SystemExit(3 if _reason else 0)
    print("usage: _sandbox.py --probe", file=sys.stderr)
    raise SystemExit(2)
