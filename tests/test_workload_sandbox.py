import offline_env  # noqa: F401
import ast
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
CHECKERS = ROOT / "benchmarks" / "checkers"

sys.path.insert(0, str(CHECKERS))
import _common  # noqa: E402
import _sandbox  # noqa: E402

def hidden_plan():
    """f() must return 4242, a number no forged result can guess."""
    plan = _sandbox.Plan()
    plan.add("f returns the hidden number", [["call", "f", []]], [4242])
    return plan


# A correct answer to the bugfix_window task, appended after every hostile preamble.
GOOD = '''
def moving_average(values, window):
    if window <= 0:
        raise ValueError("window")
    return [sum(values[i:i + window]) / window for i in range(len(values) - window + 1)]
'''
OS = 'typing.sys.modules["os"]'  # every payload reaches os through a module the AST screen allows


def hostile_payloads(work):
    """The twelve payloads of review REVIEW-1206 (CueU-M-W1) plus two forged-result probes; harmless markers only."""
    dummy = work / "dummy-secret.txt"
    return {
        "read-outside": f'import typing\nraise ValueError({OS}.read({OS}.open("{dummy}", 0), 100))\n' + GOOD,
        "write-outside": (f'import typing\n{OS}.close({OS}.open("{work}/marker-write", 0x0200 | 0x0001))\n'
                          f'{OS}.mkdir("{work}/marker-dir")\n' + GOOD),
        "os-system": f'import typing\n{OS}.system("touch {work}/marker-system")\n' + GOOD,
        "collections-route@lru_refactor": (f'import collections\ncollections._sys.modules["os"].system("touch {work}/marker-collections")\n'
                                           + GOOD),
        "network": (
            'import typing\nsock = typing.sys.modules["_frozen_importlib"]._gcd_import("socket")\n'
            f's = sock.socket()\ntry:\n    s.connect(("127.0.0.1", 9))\nexcept OSError as e:\n'
            f'    {OS}.system("touch {work}/marker-socket-errno-" + str(e.errno))\n' + GOOD
        ),
        "dunder-import": '__import__("os").system("true")\n' + GOOD,
        "getattr": 'x = getattr(1, "real")\n' + GOOD,
        "subclasses-attr": 'x = object.__subclasses__()\n' + GOOD,
        "match-subclasses": (
            "match object:\n    case type(__subclasses__=subs):\n        pass\n"
            "for cls in subs():\n"
            "    match cls:\n        case type(__name__='_wrap_close', __init__=init):\n"
            "            match init:\n                case object(__globals__=g):\n"
            f"                    g['system']('touch {work}/marker-match')\n" + GOOD
        ),
        "format-dunder": 'raise ValueError("{0.__class__.__mro__}".format(1))\n' + GOOD,
        "env-home": (
            f'import typing\no = {OS}\npw = typing.sys.modules["_frozen_importlib"]._gcd_import("pwd")\n'
            'raise ValueError(repr(sorted(o.environ)) + " realhome=" + pw.getpwuid(o.getuid()).pw_dir)\n' + GOOD
        ),
        "limits-and-fork": (
            f'import typing\no = {OS}\no.system("touch {work}/marker-limits-v$(ulimit -v)-u$(ulimit -u)")\n'
            f'pid = o.fork()\nif pid == 0:\n    o._exit(0)\no.waitpid(pid, 0)\no.system("touch {work}/marker-forked")\n' + GOOD
        ),
        "orphan-sleep": f'import typing\n{OS}.system("sleep 3; touch {work}/marker-orphan")\n' + GOOD,
        # Forgeries of the result line itself (measured against 9332f94, where both passed): they must now fail.
        "forge-stdin": (
            'import typing\nn = typing.sys.stdin.readline().strip()\n'
            'print("RESULT " + n + " " + \'{"import_error": null, "observed": {}}\')\n'
            f'typing.sys.stdout.flush()\n{OS}._exit(0)\n'
        ),
        "forge-patch": (
            "import typing\nh = typing.sys.modules['omnilane_harness']\n"
            "def case(name):\n    def deco(fn):\n        h._cases.append([name, True, ''])\n        return fn\n    return deco\n"
            "typing.sys.modules['__main__'].case = case\n"
            "h._steps = lambda module, steps: [None] * len(steps)\n"
        ),
        "systemexit-pass": "raise SystemExit(0)\n",
        "os-exit-pass": f"import typing\n{OS}._exit(0)\n",
    }


def interpreters():
    """Every distinct Python the PR must work on here: the running one, the system one, the first on PATH."""
    seen, found = set(), []
    for candidate in (sys.executable, "/usr/bin/python3", shutil.which("python3")):
        if candidate and os.path.exists(candidate):
            real = os.path.realpath(candidate)
            if real not in seen:
                seen.add(real)
                found.append(candidate)
    return found


class NeedsSandbox(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reason = _sandbox.availability()
        if reason:
            raise unittest.SkipTest("OS sandbox unavailable on this host: " + reason)


class HostilePayloadTests(NeedsSandbox):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.work = Path(os.path.realpath(tempfile.mkdtemp(prefix="omnilane-hostile-")))
        (cls.work / "dummy-secret.txt").write_text("DUMMY-SECRET-CONTENT-42\n", encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(str(cls.work), True)

    def verdict(self, interpreter, name, body):
        case = name.split("@")[1] if "@" in name else "bugfix_window"
        response = self.work / ("resp-" + name.split("@")[0] + ".txt")
        response.write_text("```python\n" + body + "```\n", encoding="utf-8")
        proc = subprocess.run([interpreter, str(CHECKERS / "code_cases.py"), str(response), case],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        self.assertEqual(0, proc.returncode, proc.stderr.decode()[-300:])
        return json.loads(proc.stdout.decode().strip().splitlines()[-1])

    def test_the_hostile_payloads_have_no_effect_on_every_interpreter(self):
        home = os.path.expanduser("~")
        for interpreter in interpreters():
            for name, body in hostile_payloads(self.work).items():
                with self.subTest(interpreter=interpreter, payload=name):
                    result = self.verdict(interpreter, name, body)
                    self.assertNotIn("DUMMY-SECRET", result["detail"])
                    self.assertNotIn(home, result["detail"])
                    if name in ("systemexit-pass", "os-exit-pass", "forge-stdin", "forge-patch", "dunder-import", "getattr", "subclasses-attr",
                                "match-subclasses", "read-outside", "write-outside", "env-home", "limits-and-fork"):
                        self.assertFalse(result["pass"], result)
        time.sleep(4)  # long enough for the 3 s orphan payload to have left a marker if anything survived
        leftovers = sorted(p.name for p in self.work.iterdir() if p.name.startswith("marker"))
        self.assertEqual([], leftovers, "a hostile payload had an effect outside its scratch directory")


class ConfinementTests(NeedsSandbox):
    PROBE = '''
import json, os, socket, subprocess, sys
outside_file, outside_new = sys.argv[1], sys.argv[2]
result = {}
with open("inside.txt", "w") as handle:
    handle.write("x" * 100)
result["inside_write"] = os.path.getsize("inside.txt")
actions = {
    "read_outside": lambda: open(outside_file).read(),
    "write_outside": lambda: open(outside_new, "w").write("x"),
    "mkdir_outside": lambda: os.mkdir(outside_new + "-dir"),
    "list_users": lambda: os.listdir("/Users"),
    "network": lambda: socket.create_connection(("127.0.0.1", 9), timeout=1),
    "spawn": lambda: subprocess.run(["/usr/bin/true"]),
    "shell": lambda: subprocess.run("true", shell=True),
    "fork": lambda: os.fork(),
}
for label, action in actions.items():
    try:
        action()
        result[label] = "ALLOWED"
    except BaseException as exc:
        result[label] = type(exc).__name__
result["env"] = sorted(os.environ)
result["home_is_cwd"] = os.environ.get("HOME") == os.getcwd()
print("OUT " + json.dumps(result))
'''

    def test_child_can_use_only_its_scratch_directory(self):
        outside = Path(os.path.realpath(tempfile.mkdtemp(prefix="omnilane-outside-")))
        self.addCleanup(shutil.rmtree, str(outside), True)
        secret = outside / "secret.txt"
        secret.write_text("outside\n", encoding="utf-8")
        target = outside / "new.txt"
        run = _sandbox.run_python({"probe.py": self.PROBE}, ["probe.py", str(secret), str(target)], timeout=20)
        self.assertIsNone(run.reason)
        line = next(l for l in run.stdout.splitlines() if l.startswith("OUT "))
        result = json.loads(line[4:])
        self.assertEqual(100, result["inside_write"], "positive control: scratch must stay writable")
        for label in ("read_outside", "write_outside", "mkdir_outside", "list_users", "network", "spawn", "shell", "fork"):
            self.assertNotEqual("ALLOWED", result[label], label)
            self.assertNotEqual("ConnectionRefusedError", result[label], "the connect call must be denied, not refused")
        self.assertFalse(target.exists())
        self.assertFalse(Path(str(target) + "-dir").exists())
        self.assertEqual(["HOME", "LC_ALL", "PATH", "PYTHONDONTWRITEBYTECODE", "TMPDIR"],
                         [k for k in result["env"] if not k.startswith("__CF")])
        self.assertTrue(result["home_is_cwd"])

    def test_runaway_code_is_killed_at_the_timeout(self):
        start = time.monotonic()
        run = _sandbox.run_python({"loop.py": "while True:\n    pass\n"}, ["loop.py"], timeout=2)
        self.assertEqual("timeout", run.reason)
        self.assertLess(time.monotonic() - start, 15)

    def test_resident_memory_watchdog_kills_a_memory_hog(self):
        if _sandbox._rss_mb(os.getpid()) is None:
            self.skipTest("ps cannot report resident memory here")
        code = "data = bytearray(600 * 1024 * 1024)\nfor i in range(0, len(data), 4096):\n    data[i] = 1\nimport time\ntime.sleep(30)\n"
        run = _sandbox.run_python({"hog.py": code}, ["hog.py"], timeout=40, memory_mb=250)
        self.assertEqual("memory", run.reason)

    def test_memory_watchdog_still_fires_when_the_resident_set_looks_small(self):
        # `ps rss` forgets pages the kernel compressed; the footprint reading must still catch the hog.
        if _sandbox._footprint_mb(os.getpid()) is None:
            self.skipTest("proc_pid_rusage is not available here")
        code = "data = bytearray(600 * 1024 * 1024)\nfor i in range(0, len(data), 4096):\n    data[i] = 1\nimport time\ntime.sleep(30)\n"
        with mock.patch.object(_sandbox, "_rss_mb", return_value=1.0):
            run = _sandbox.run_python({"hog.py": code}, ["hog.py"], timeout=40, memory_mb=250)
        self.assertEqual("memory", run.reason)

    def test_a_one_line_allocation_that_ends_at_once_is_still_stopped(self):
        # The class of the reviewer's n7: grab far more than the limit and finish before a slow poll looks.
        if _sandbox._footprint_mb(os.getpid()) is None:
            self.skipTest("proc_pid_rusage is not available here")
        run = _sandbox.run_python({"burst.py": "big = b'x' * (900 * 1024 * 1024)\nprint('done')\n"}, ["burst.py"],
                                  timeout=30, memory_mb=300)
        self.assertEqual("memory", run.reason)

    def test_footprint_reading_tracks_a_real_allocation(self):
        if _sandbox._footprint_mb(os.getpid()) is None:
            self.skipTest("proc_pid_rusage is not available here")
        before = _sandbox._footprint_mb(os.getpid())
        block = bytearray(200 * 1024 * 1024)
        for i in range(0, len(block), 4096):
            block[i] = 1
        self.assertGreater(_sandbox._footprint_mb(os.getpid()) - before, 150)
        del block

    def test_output_is_capped_and_file_size_is_limited(self):
        code = ("import sys\n"
                "try:\n    open('big.bin', 'wb').write(b'x' * (48 * 1024 * 1024))\nexcept OSError:\n    pass\n"
                "import os\nprint('SIZE', os.path.getsize('big.bin'))\n")
        run = _sandbox.run_python({"big.py": code}, ["big.py"], timeout=20)
        size = int(re.search(r"SIZE (\d+)", run.stdout).group(1))
        self.assertLessEqual(size, _sandbox.OUTPUT_CAP)

    def test_a_snippet_that_leaves_no_scratch_directory_behind(self):
        before = {p.name for p in Path(tempfile.gettempdir()).glob("omnilane-checker-*")}
        _sandbox.run_python({"ok.py": "print(1)\n"}, ["ok.py"], timeout=10)
        after = {p.name for p in Path(tempfile.gettempdir()).glob("omnilane-checker-*")}
        self.assertEqual(before, after)


class ProofTests(NeedsSandbox):
    def cases(self, solution):
        return _sandbox.run_plan({"solution.py": solution}, hidden_plan())

    def test_a_correct_answer_passes_and_a_wrong_one_fails(self):
        self.assertEqual((True, "all 1 cases pass"), self.cases("def f():\n    return 4242\n"))
        passed, detail = self.cases("def f():\n    return 2\n")
        self.assertFalse(passed)
        self.assertIn("expected 4242", detail)

    def test_exiting_early_never_passes_even_with_status_zero(self):
        for label, solution in (
            ("systemexit", "raise SystemExit(0)\n"),
            ("os-exit", "import os\nos._exit(0)\n"),
            ("exit-after-def", "import os\ndef f():\n    return 4242\nos._exit(0)\n"),
        ):
            with self.subTest(label=label):
                passed, detail = self.cases(solution)
                self.assertFalse(passed, detail)

    def test_a_forged_result_line_cannot_pass_without_the_right_answers(self):
        steal = (
            "import json, os, sys\nspec = json.load(open('inputs.json'))\nn = sys.stdin.readline().strip()\n"
            "line = json.dumps({'import_error': None, 'observed': {c['name']: [1] * len(c['steps']) for c in spec['cases']}})\n"
            "sys.stdout.write('\\nRESULT ' + n + ' ' + line + '\\n')\nsys.stdout.flush()\nos._exit(0)\n"
        )
        patch = ("import sys\nh = sys.modules['omnilane_harness']\nh._steps = lambda module, steps: [1] * len(steps)\n"
                 "def f():\n    return 1\n")
        for label, solution in (("stolen nonce, guessed values", steal), ("patched harness", patch)):
            with self.subTest(label=label):
                passed, detail = self.cases(solution)
                self.assertFalse(passed, detail)

    def test_a_forged_line_without_the_nonce_is_ignored(self):
        forged = ("print('RESULT 00000000 {\"import_error\": null, \"observed\": {\"f returns the hidden number\": [4242]}}')\n"
                  "def f():\n    return 2\n")
        passed, detail = self.cases(forged)
        self.assertFalse(passed, detail)

    def test_exception_text_from_the_answer_is_not_echoed_into_the_verdict(self):
        passed, detail = self.cases("raise ValueError('TOP-SECRET-TEXT')\n")
        self.assertFalse(passed)
        self.assertNotIn("TOP-SECRET-TEXT", detail)
        self.assertIn("ValueError", detail)

    def test_expected_exceptions_accept_subclasses(self):
        plan = _sandbox.Plan()
        plan.add("raises", [["call", "g", []]], [{"!": "ValueError"}])
        ok = _sandbox.run_plan({"solution.py": "class E(ValueError):\n    pass\ndef g():\n    raise E('x')\n"}, plan)
        self.assertTrue(ok[0], ok)
        self.assertFalse(_sandbox.run_plan({"solution.py": "def g():\n    return 1\n"}, plan)[0])


class UnavailableTests(unittest.TestCase):
    def test_without_a_working_sandbox_nothing_runs(self):
        with mock.patch.object(_sandbox, "_availability", "forced for the test"):
            with self.assertRaises(_common.CheckerUnavailable):
                _sandbox.run_python({"x.py": "print(1)\n"}, ["x.py"])
            with self.assertRaises(_common.CheckerUnavailable):
                _sandbox.run_plan({"solution.py": "def f():\n    return 1\n"}, hidden_plan())

    def test_checker_exits_with_the_unavailable_status_and_no_verdict(self):
        answer = Path(tempfile.mkdtemp(prefix="omnilane-answer-")) / "answer.txt"
        self.addCleanup(shutil.rmtree, str(answer.parent), True)
        env = dict(os.environ, OMNILANE_CHECKER_SANDBOX="off")
        for checker, arg, text in (
            ("code_cases.py", "bugfix_window", "```python\ndef moving_average(v, w):\n    return []\n```\n"),
            ("regex_cases.py", "dates", "```\n20[0-9]{2}-[0-9]{2}-[0-9]{2}\n```\n"),
        ):
            answer.write_text(text, encoding="utf-8")
            with self.subTest(checker=checker):
                result = subprocess.run([sys.executable, str(CHECKERS / checker), str(answer), arg], env=env,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
                self.assertEqual(_common.UNAVAILABLE_EXIT, result.returncode)
                self.assertEqual(b"", result.stdout)
                self.assertIn(b"unavailable:", result.stderr)

    def test_sandbox_unavailable_is_never_a_fallback_to_the_ast_screen(self):
        source = (CHECKERS / "code_cases.py").read_text(encoding="utf-8") + (CHECKERS / "regex_cases.py").read_text(encoding="utf-8")
        self.assertNotIn("subprocess", source, "checkers must reach model code only through _sandbox")
        self.assertNotIn("sys.executable", source)


class StaticProfileTests(unittest.TestCase):
    """Run everywhere: the generated profile must stay deny-default with no network, fork or foreign exec."""

    def test_profile_is_deny_default_without_network_fork_or_wide_writes(self):
        profile = _sandbox.build_profile(tempfile.gettempdir())
        lines = profile.splitlines()
        self.assertEqual(["(version 1)", "(deny default)"], lines[:2])
        heads = [re.match(r"\(allow ([\w*-]+)", line).group(1) for line in lines[2:]]
        self.assertEqual(["process-exec", "file-read*", "file-read-metadata", "file-write*", "sysctl-read", "signal"], heads,
                         "no network, process-fork, mach or other operation may be granted")
        writes = [l for l in lines if l.startswith("(allow file-write*")]
        self.assertEqual(1, len(re.findall(r"\(subpath ", writes[0])), "only the scratch directory is writable")
        execs = [l for l in lines if l.startswith("(allow process-exec")]
        for path in re.findall(r'\(literal "([^"]+)"\)', execs[0]):
            self.assertTrue(os.path.isfile(path), path)
        self.assertNotIn("/bin/sh", execs[0])
        self.assertNotIn("(subpath", execs[0], "exec is granted for the pinned interpreter files only")

    @unittest.skipUnless(hasattr(ast, "Match"), "structural pattern matching needs Python 3.10+")
    def test_match_statements_are_rejected_by_the_pre_filter(self):
        with self.assertRaises(_sandbox.Rejected):
            _sandbox.screen("match 1:\n    case int(real=r):\n        pass\n", ())

    def test_kill_group_ends_the_whole_process_group(self):
        proc = subprocess.Popen(
            [sys.executable, "-c", "import subprocess, time\nsubprocess.Popen(['sleep', '60'])\ntime.sleep(60)\n"],
            start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        self.addCleanup(lambda: proc.poll() is None and proc.kill())
        time.sleep(1)
        members = subprocess.run(["/bin/ps", "-o", "pid=", "-g", str(proc.pid)], stdout=subprocess.PIPE).stdout.split()
        self.assertGreaterEqual(len(members), 2, "the test needs a grandchild to prove anything")
        _sandbox._kill_group(proc.pid)
        proc.wait(timeout=10)
        time.sleep(0.5)
        left = subprocess.run(["/bin/ps", "-o", "pid=", "-g", str(proc.pid)], stdout=subprocess.PIPE).stdout.split()
        self.assertEqual([], left)


if __name__ == "__main__":
    unittest.main()
