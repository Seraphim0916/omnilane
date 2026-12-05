"""Run model-written Python only inside an operating-system sandbox.

Model answers are untrusted code. An AST screen cannot confine Python (allowed modules such as
`typing` and `collections` carry `sys`, and `sys.modules` reaches `os`), so the screen below is only a
cheap pre-filter. The boundary is the OS:

* macOS: `/usr/bin/sandbox-exec` with a deny-default profile. The child may read the interpreter's own
  runtime files and its scratch directory, may write only inside the scratch directory, and may not use
  the network, fork, or exec anything except the pinned interpreter. File metadata (existence, size, time)
  of the interpreter's parent directories is readable; file contents elsewhere are not.
* The child also runs with CPU, file-size, process and open-file limits, in its own process group that is
  killed on timeout, and under a memory watchdog (physical footprint, which counts compressed pages, read every few
  milliseconds; `ps` rss as fallback), because macOS refuses to lower RLIMIT_AS.
* Anywhere else, or if a self-test shows the sandbox does not confine, `CheckerUnavailable` is raised and
  nothing runs. There is never a fallback to the AST screen alone.

Pass/fail is proven by the harness, not by an exit status: the sandboxed child only observes (it runs the
answer on inputs the parent wrote and reports what came back), the parent holds every expected value, and
only a stdout line `RESULT <nonce> <json>` counts. The parent sends the nonce on stdin and the child reads it
only after the work is done. A snippet that exits early (even with status 0), crashes or hangs never produces
that line, and a forged line has to carry the right answers. A model-written test file (`tests_slugify`) is
never run: its literal checks are read as data and scored by the parent (`code_cases.slugify_checks`).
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
OUTPUT_CAP = 32 * 1024 * 1024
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


FAST_POLL_SECONDS = 0.005
_LIBPROC = None


def _footprint_mb(pid: int):
    """Physical footprint (resident + compressed pages), the figure Activity Monitor calls "Memory".

    `ps rss` drops pages the kernel has compressed, so a large block of constant data can sit far above
    the limit while `rss` stays small. `ri_phys_footprint` (byte offset 72 of the `rusage_info_v0`
    struct filled by `proc_pid_rusage`) keeps counting them.
    """
    global _LIBPROC
    if sys.platform != "darwin":
        return None
    try:
        if _LIBPROC is None:
            import ctypes
            _LIBPROC = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
        import ctypes
        buf = ctypes.create_string_buffer(512)
        if _LIBPROC.proc_pid_rusage(ctypes.c_int(pid), ctypes.c_int(0), buf) != 0:
            return None
        return int.from_bytes(buf.raw[72:80], "little") / 1048576.0
    except (OSError, AttributeError):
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
                # The footprint call is in-process and cheap, so it is polled every few milliseconds: a
                # snippet that grabs a gigabyte and ends within a quarter second is still seen. The slower
                # `ps` reading (spawns a process) is the fallback and is read every 0.25 s.
                fast = _footprint_mb(os.getpid()) is not None
                next_slow = 0.0
                while True:
                    if proc.poll() is not None:
                        break
                    now = time.monotonic()
                    if now >= deadline:
                        reason = "timeout"
                        break
                    readings = [_footprint_mb(proc.pid)] if fast else []
                    if not fast or now >= next_slow:
                        readings.append(_rss_mb(proc.pid))
                        next_slow = now + 0.25
                    known = [value for value in readings if value is not None]
                    if known and max(known) > memory_mb:
                        reason = "memory"
                        break
                    time.sleep(FAST_POLL_SECONDS if fast else 0.25)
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
# The child only *observes*: it runs the answer on inputs the parent wrote and reports what came back.
# The parent holds every expected value (the child never sees one), so a forged result line has to carry the
# right answers, which means solving the task. Early exits and crashes never produce a nonce line at all.

PRELUDE = r'''
import json, sys

_import_error = None


def load(name):
    """Import the model's module; a failure (including SystemExit) is recorded, never propagated."""
    global _import_error
    try:
        return __import__(name)
    except BaseException as exc:
        _import_error = type(exc).__name__
        return None


def _thaw(value):
    if isinstance(value, dict) and set(value) == {"t"}:
        return tuple(_thaw(v) for v in value["t"])
    if isinstance(value, list):
        return [_thaw(v) for v in value]
    return value


def _norm(value):
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple)):
        return [_norm(v) for v in value]
    return {"?": type(value).__name__}


def _error(exc):
    return {"!": [c.__name__ for c in type(exc).__mro__ if c is not object][:8]}


def _steps(module, steps):
    out, obj = [], None
    for step in steps:
        try:
            kind = step[0]
            if kind == "call":
                out.append(_norm(getattr(module, step[1])(*_thaw(step[2]))))
            elif kind == "chain":
                value = getattr(module, step[1][0])(*_thaw(step[2]))
                for name in step[1][1:]:
                    value = getattr(module, name)(value)
                out.append(_norm(value))
            elif kind == "new":
                obj = getattr(module, step[1])(*_thaw(step[2]))
                out.append(None)
            elif kind == "m":
                out.append(_norm(getattr(obj, step[1])(*_thaw(step[2]))))
            elif kind == "len":
                out.append(len(obj))
            elif kind == "rx":
                import re
                rx = re.compile(step[1])
                out.append("".join("1" if rx.fullmatch(text) else "0" for text in step[2]))
            else:
                out.append({"!": ["BadStep"]})
        except BaseException as exc:
            out.append(_error(exc))
    return out


def emit(payload):
    """Read the nonce only now, after the work is done, and print the one line the parent trusts."""
    nonce = sys.stdin.readline().strip()
    sys.stdout.write("\nRESULT " + nonce + " " + json.dumps(payload) + "\n")
    sys.stdout.flush()


def observe(module_name, spec):
    module = load(module_name) if module_name else None
    observed = None
    if _import_error is None:
        observed = {case["name"]: _steps(module, case["steps"]) for case in spec["cases"]}
    emit({"import_error": _import_error, "observed": observed})
'''

OBSERVE_SCRIPT = """
import json, os, sys
sys.path.insert(0, os.getcwd())
import omnilane_harness as h
spec = json.load(open("inputs.json", encoding="utf-8"))
h.observe(spec.get("module"), spec)
"""

Proven = namedtuple("Proven", "ok payload detail")


def crash_kind(stderr: str) -> str:
    lines = [line for line in stderr.strip().splitlines() if line.strip()]
    match = re.match(r"([A-Za-z_][\w.]*)(?::|$)", lines[-1]) if lines else None
    return match.group(1) if match else "unknown"


def run_proven(files, script, timeout: int = 10, memory_mb: int = DEFAULT_MEMORY_MB) -> Proven:
    """Run `script` (which must end by calling emit()/observe()); trust only the nonce-carrying line."""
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


def tup(*items):
    """A tuple argument inside a step (JSON has none)."""
    return {"t": list(items)}


def same(got, want, tol, strict):
    if isinstance(want, dict):
        if "*" in want:
            return True
        return isinstance(got, dict) and want.get("!") in got.get("!", [])
    if isinstance(want, list):
        return isinstance(got, list) and len(got) == len(want) and all(same(g, w, tol, strict) for g, w in zip(got, want))
    if isinstance(want, bool):
        return got is want if strict else (isinstance(got, (bool, int, float)) and got == want)
    if isinstance(want, (int, float)):
        return isinstance(got, (int, float)) and not isinstance(got, bool) and abs(got - want) <= tol
    return got == want and not isinstance(got, (dict, list))


def show(value):
    if isinstance(value, dict) and "!" in value:
        return "an exception (%s)" % clean((value["!"] or ["?"])[0], 30)
    if isinstance(value, dict) and "*" in value:
        return "anything"
    return clean(json.dumps(value, ensure_ascii=False), 50)


class Plan:
    """What to run (steps per named case) together with the answer the parent expects for every step."""

    def __init__(self, module: str = "solution", tol: float = 1e-9):
        self.module, self.tol = module, tol
        self.cases, self.want, self.strict = [], {}, set()

    def add(self, name, steps, want, strict=False):
        assert len(steps) == len(want), name
        self.cases.append({"name": name, "steps": steps})
        self.want[name] = want
        if strict:
            self.strict.add(name)

    def spec(self):
        return {"module": self.module, "cases": self.cases}

    def judge(self, payload):
        if payload.get("import_error"):
            return False, "answer failed to import: " + clean(payload["import_error"], 60)
        observed = payload.get("observed")
        if not isinstance(observed, dict) or set(observed) != set(self.want):
            return False, "harness incomplete: the reported cases do not match the plan"
        failures = []
        for case in self.cases:
            name = case["name"]
            got, want = observed[name], self.want[name]
            if not isinstance(got, list) or len(got) != len(want):
                failures.append("case %s: wrong number of observations" % name)
                continue
            for index, (g, w) in enumerate(zip(got, want)):
                if not same(g, w, self.tol, name in self.strict):
                    step = clean(json.dumps(case["steps"][index], ensure_ascii=False), 70)
                    failures.append("case %s failed at %s: got %s, expected %s" % (name, step, show(g), show(w)))
                    break
        if failures:
            return False, clean(failures[0] + (" (+%d more cases)" % (len(failures) - 1) if len(failures) > 1 else ""), 300)
        return True, "all %d cases pass" % len(self.cases)


def run_observed(files, spec, timeout: int = 10, memory_mb: int = DEFAULT_MEMORY_MB) -> Proven:
    return run_proven(dict(files, **{"inputs.json": json.dumps(spec)}), OBSERVE_SCRIPT, timeout, memory_mb)


def run_plan(files, plan: Plan, timeout: int = 10, memory_mb: int = DEFAULT_MEMORY_MB):
    """Return (passed, detail): pass needs a proven result whose every observation equals the parent's expectation."""
    proven = run_observed(files, plan.spec(), timeout, memory_mb)
    return plan.judge(proven.payload) if proven.ok else (False, proven.detail)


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
