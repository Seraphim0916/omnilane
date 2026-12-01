"""Grok dispatch confirmation: json output split, judgment, runner behavior, end to end."""
import offline_env  # noqa: F401
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts/lib"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dispatch_confirmation as dc  # noqa: E402
import grok_json_output  # noqa: E402
from test_dispatch_confirmation import JobFixture  # noqa: E402
import test_resign_per_selector as sel  # noqa: E402

# The shape `grok -p --output-format json` printed for a real dispatch on 2026-12-01.
SUCCESS = {"text": "Reading note.txt now.\n\nalpha\nbeta\ngamma", "stopReason": "end_turn",
           "sessionId": "01a230fe-30c4-7281-9c4d-724be690054c", "requestId": "r", "cwd": "/w",
           "usage": {}, "num_turns": 2, "modelUsage": {"grok-4.7": {}}}
# Error objects: before the session started, and after part of a reply was printed.
EARLY_ERROR = {"type": "error", "message": "Couldn't set model 'grok-4.6': unknown model id"}
PARTIAL_ERROR = {"type": "error", "message": "You've reached your usage limit", "cwd": "/w",
                 "text": "Partial answer before the limit"}


class SplitTests(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.dir = Path(holder.name)
        self.out = self.dir / "out.txt.tmp"
        self.raw = self.dir / "out.txt.result.json"

    def split(self, data, rc=0):
        self.out.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode() + b"\n")
        return grok_json_output.split(self.out, self.raw, rc)

    def test_a_completed_run_prints_its_text_plus_one_newline_and_keeps_the_object_private(self):
        self.assertTrue(self.split(SUCCESS))
        self.assertEqual(self.out.read_bytes(), b"Reading note.txt now.\n\nalpha\nbeta\ngamma\n")
        self.assertEqual(json.loads(self.raw.read_text()), SUCCESS)
        self.assertEqual(self.raw.stat().st_mode & 0o777, 0o600)

    def test_a_failed_run_keeps_only_its_partial_text_without_a_newline(self):
        self.assertTrue(self.split(PARTIAL_ERROR, rc=1))
        self.assertEqual(self.out.read_bytes(), b"Partial answer before the limit")
        self.assertTrue(self.split(EARLY_ERROR, rc=1))
        self.assertEqual(self.out.read_bytes(), b"")
        self.assertEqual(json.loads(self.raw.read_text()), EARLY_ERROR)

    def test_a_non_zero_exit_never_adds_the_completion_newline(self):
        hook_stop = dict(SUCCESS, stopReason="hook_stopped", error="stopped by hook")
        self.assertTrue(self.split(hook_stop, rc=1))
        self.assertEqual(self.out.read_bytes(), SUCCESS["text"].encode())

    def test_anything_else_is_left_byte_for_byte_and_a_stale_object_is_removed(self):
        self.split(SUCCESS)
        for data in (b"Error: something broke\n", b"", b"[1, 2]\n", b'{"text": 3}\n'):
            self.assertFalse(self.split(data, rc=2))
            self.assertEqual(self.out.read_bytes(), data)
            self.assertFalse(self.raw.exists())


class GrokJudgmentTests(JobFixture):
    def grok_job(self, result=None, **kwargs):
        return self.job(vendor="grok", model="grok-4.7", effort="high", cid="grok/grok-4-7-high",
                        result=result, **kwargs)

    def test_the_billed_model_or_its_build_name_is_a_match(self):
        self.assertEqual(dc.record(self.grok_job(SUCCESS), 0)[0], dc.MATCH)
        build = dict(SUCCESS, modelUsage={"grok-4.7-build": {}})
        self.assertEqual(dc.record(self.grok_job(build), 0)[0], dc.MATCH)
        entry = dc.ledger()[-1]
        self.assertEqual((entry["evidence_tier"], entry["source"], entry["observed_models"]),
                         ("billed-model", "modelUsage", ["grok-4.7-build"]))

    def test_another_model_withholds_the_answer_and_refuses_the_row(self):
        status, message = dc.record(self.grok_job(dict(SUCCESS, modelUsage={"grok-4.6": {}})), 0)
        self.assertEqual(status, dc.MISMATCH)
        self.assertIn("withheld", message)
        self.assertIn("grok/grok-4-7-high", dc.mismatches())
        # A prefix is not the model: only the exact `-build` suffix is accepted, as in the probe.
        status, _ = dc.record(self.grok_job(dict(SUCCESS, modelUsage={"grok-4.7-mini": {}})), 0)
        self.assertEqual(status, dc.MISMATCH)

    def test_another_billed_model_beside_the_requested_one_withholds_without_refusing(self):
        for usage in ({"grok-4.7": {}, "grok-4.6": {}}, {"grok-4.6": {}, "grok-4.7-build": {}}):
            with self.subTest(usage=sorted(usage)):
                status, message = dc.record(self.grok_job(dict(SUCCESS, modelUsage=usage)), 0)
                self.assertEqual(status, dc.UNEXPECTED)
                self.assertIn("withheld", message)
                self.assertEqual(dc.ledger()[-1]["unexpected_models"], ["grok-4.6"])
        self.assertEqual(dc.mismatches(), {})
        script = str(REPO / "scripts/lib/dispatch_confirmation.py")
        job = self.grok_job(dict(SUCCESS, modelUsage={"grok-4.7": {}, "grok-4.6": {}}))
        self.assertEqual(subprocess.run([sys.executable, script, "record", str(job), "0"],
                                        capture_output=True).returncode, 3)
        # Claude keeps its reviewed rule: a helper model beside the requested one is a match.
        claude = self.job(result=dict(result="ok", modelUsage={"claude-sonnet-5-5": {}, "claude-haiku-4-5": {}}))
        self.assertEqual(dc.record(claude, 0)[0], dc.MATCH)

    def test_no_model_information_stays_pending(self):
        for result in (dict(SUCCESS, modelUsage={}), {k: v for k, v in SUCCESS.items() if k != "modelUsage"}):
            self.assertEqual(dc.record(self.grok_job(result), 0)[0], dc.UNKNOWN)
        self.assertEqual(dc.record(self.grok_job(), 0)[0], dc.UNKNOWN)  # no json object kept
        unreadable = self.grok_job()
        (unreadable / "out.txt.result.json").write_text("{not json")
        self.assertEqual(dc.observe("grok", unreadable)["source"], "json result unreadable")
        self.assertEqual(dc.record(unreadable, 0)[0], dc.UNKNOWN)
        self.assertEqual(dc.mismatches(), {})

    def test_an_error_object_is_an_environment_failure_not_a_model_answer(self):
        for error in (EARLY_ERROR, dict(PARTIAL_ERROR, modelUsage={"grok-4.6": {}})):
            job = self.grok_job(error)
            self.assertTrue(dc.observe("grok", job)["environment"])
            self.assertEqual(dc.record(job, 0)[0], "skipped")
        self.assertEqual(dc.record(self.grok_job(dict(SUCCESS, modelUsage={"grok-4.6": {}})), 1)[0], "skipped")
        self.assertEqual((dc.ledger(), dc.mismatches()), ([], {}))

    def test_grok_is_confirmable_in_status(self):
        overlay = json.loads((self.grok_job() / "aa-transport-overlay.json").read_text())
        report = dc.status(overlay)
        self.assertTrue(report["grok"]["confirmable"])
        self.assertNotIn("names no model", " ".join(dc.describe(report)))


FAKE_GROK = r"""#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
calls = Path(os.environ["FAKE_GROK_CALLS"])
with calls.open("a") as log:
    log.write(json.dumps(sys.argv[1:]) + "\n")
n = len(calls.read_text().splitlines())
steps = json.loads(os.environ["FAKE_GROK_STEPS"])
step = steps[min(n, len(steps)) - 1]
if step.get("sleep"):
    import time
    time.sleep(step["sleep"])  # json output is printed only when the run ends
sys.stdout.write(step["stdout"])
sys.stderr.write(step.get("stderr", ""))
sys.exit(step.get("rc", 0))
"""


def body(obj):
    return json.dumps(obj) + "\n"


def expected_unsupervised_timeout_rc(path):
    """Mirror scripts/lib/common.sh resolve_timeout_cmd() + run_with_timeout()."""
    if shutil.which("timeout", path=path) or shutil.which("gtimeout", path=path):
        return 124
    if shutil.which("perl", path=path):
        return 142
    raise AssertionError("neither timeout/gtimeout nor perl is available in test PATH")


def path_without_timeout_cmds(path, target_dir):
    target_dir.mkdir(parents=True, exist_ok=True)
    for entry in path.split(os.pathsep):
        if not entry or not os.path.isdir(entry):
            continue
        for item in Path(entry).iterdir():
            if item.name in ("timeout", "gtimeout"):
                continue
            link = target_dir / item.name
            if not link.exists() and not link.is_symlink():
                link.symlink_to(item)
    return str(target_dir)


class GrokRunnerTests(unittest.TestCase):
    """run-grok.sh single shot: out.txt, exit code, retries and quota stops as plain output gave them."""

    def run_runner(self, steps, attempts=3, thread=False, timeout="10", supervised=False, strip_timeout_cmd=False):
        from offline_env import fixture_environment_with_isolated_tools
        holder = tempfile.TemporaryDirectory(prefix="omnilane-gj-")
        self.addCleanup(holder.cleanup)
        tmp = Path(holder.name)
        fake = tmp / "fake-grok"
        fake.write_text(FAKE_GROK)
        fake.chmod(0o755)
        prompt = tmp / "prompt"
        prompt.write_text("task\n")
        # Synthetic human operator, as in test_grok_readiness: the gate is not under test here.
        env = {name: value for name, value in fixture_environment_with_isolated_tools(self).items()
               if not name.startswith("OMNILANE_AA_") and name != "OMNILANE_DEPTH"}
        if strip_timeout_cmd:
            env["PATH"] = path_without_timeout_cmds(env["PATH"], tmp / "bin-no-timeout")
        self._last_runner_path = env["PATH"]
        if supervised:
            env["OMNILANE_JOB_SUPERVISED"] = "1"
        env.update(GROK_BIN=str(fake), OMNILANE_REPO=str(REPO), OMNILANE_TIMEOUT=timeout,
                   OMNILANE_AA_OPERATOR_ASSERTED_HUMAN="1", TMPDIR=str(tmp),
                   OMNILANE_GROK_MAX_ATTEMPTS=str(attempts), FAKE_GROK_CALLS=str(tmp / "calls"),
                   FAKE_GROK_STEPS=json.dumps(steps))
        for key in ("OMNILANE_INBOX", "OMNILANE_THREAD_MODE", "OMNILANE_THREAD_ID",
                    "CONTEXT_MODE_MCP_SENTINEL_DIR"):
            env.pop(key, None)
        if thread:
            env.update(OMNILANE_THREAD_MODE="resume", OMNILANE_THREAD_ID="01a230fe-30c4-7281-9c4d-724be690054c")
        result = subprocess.run(["/bin/bash", str(REPO / "scripts/runners/run-grok.sh"), "advise",
                                 str(tmp), "grok-4.7", "high", str(prompt), str(tmp / "out.txt")],
                                env=env, text=True, capture_output=True, timeout=60)
        calls = [json.loads(line) for line in (tmp / "calls").read_text().splitlines()] \
            if (tmp / "calls").exists() else []
        return result, tmp, calls

    def test_success_writes_plain_text_and_keeps_the_billed_model(self):
        result, tmp, calls = self.run_runner([dict(stdout=body(SUCCESS))])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((tmp / "out.txt").read_bytes(), b"Reading note.txt now.\n\nalpha\nbeta\ngamma\n")
        self.assertEqual(json.loads((tmp / "out.txt.result.json").read_text()), SUCCESS)
        self.assertEqual((tmp / "out.txt.result.json").stat().st_mode & 0o777, 0o600)
        self.assertEqual(calls[0][calls[0].index("--output-format") + 1], "json")
        self.assertEqual(len(calls), 1)
        self.assertFalse((tmp / "out.txt.stderr.log").exists())

    def test_a_thread_resume_uses_the_same_split(self):
        result, tmp, calls = self.run_runner([dict(stdout=body(SUCCESS))], thread=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--resume", calls[0])
        self.assertEqual((tmp / "out.txt").read_bytes(), SUCCESS["text"].encode() + b"\n")

    def test_empty_text_is_retried_like_empty_plain_output(self):
        empty = dict(SUCCESS, text="", stopReason="cancelled")
        result, tmp, calls = self.run_runner([dict(stdout=body(empty)), dict(stdout=body(SUCCESS))])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(calls), 2)
        self.assertEqual((tmp / "out.txt").read_bytes(), SUCCESS["text"].encode() + b"\n")
        self.assertEqual(json.loads((tmp / "out.txt.result.json").read_text()), SUCCESS)

    def test_a_usage_limit_stops_at_once_and_keeps_the_partial_text(self):
        stderr = "Error: You've reached your free Grok Build usage limit for now.\n"
        result, tmp, calls = self.run_runner([dict(stdout=body(PARTIAL_ERROR), stderr=stderr, rc=1)])
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(calls), 1)
        self.assertEqual((tmp / "out.txt").read_bytes(), b"Partial answer before the limit")
        self.assertIn("usage limit", (tmp / "out.txt.stderr.log").read_text())

    def test_an_error_without_text_counts_as_no_output(self):
        stderr = "Error: Couldn't set model 'grok-4.6'\n"
        result, tmp, calls = self.run_runner([dict(stdout=body(EARLY_ERROR), stderr=stderr, rc=1)], attempts=2)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(calls), 2)
        self.assertEqual((tmp / "out.txt").read_bytes(), b"")
        self.assertIn("grok produced no output after 2 attempts", (tmp / "out.txt.stderr.log").read_text())

    def test_a_timed_out_call_is_not_retried_on_either_timeout_path(self):
        late = dict(stdout=body(SUCCESS), sleep=30)
        cases = (
            ("unsupervised_host_path", False, False),
            ("unsupervised_perl_fallback", False, True),
            ("supervised_watchdog", True, False),
        )
        for label, supervised, strip_timeout_cmd in cases:
            with self.subTest(case=label, supervised=supervised, strip_timeout_cmd=strip_timeout_cmd):
                result, tmp, calls = self.run_runner(
                    [late], attempts=5, timeout="2", supervised=supervised,
                    strip_timeout_cmd=strip_timeout_cmd,
                )
                if strip_timeout_cmd:
                    self.assertIsNone(shutil.which("timeout", path=self._last_runner_path))
                    self.assertIsNone(shutil.which("gtimeout", path=self._last_runner_path))
                expected_rc = 142 if supervised else expected_unsupervised_timeout_rc(self._last_runner_path)
                if strip_timeout_cmd:
                    self.assertEqual(expected_rc, 142)
                self.assertEqual(result.returncode, expected_rc, result.stderr)
                self.assertEqual(len(calls), 1, "a timeout must not start the same task again")
                self.assertEqual((tmp / "out.txt").read_bytes(), b"")
                self.assertFalse((tmp / "out.txt.result.json").exists())
                log = (tmp / "out.txt.stderr.log").read_text()
                self.assertIn(f"timed out after 2s (exit {expected_rc}); not retried", log)
                self.assertIn("no partial answer was kept", log)
                self.assertNotIn("produced no output", log)

    def test_an_object_from_an_earlier_attempt_is_never_left_for_judgment(self):
        # The first attempt answers with empty text (kept object, retried); the
        # second prints an object the splitter cannot write as text.
        empty = dict(SUCCESS, text="")
        unwritable = '{"text": "\\ud800", "modelUsage": {"grok-4.6": {}}}\n'
        result, tmp, calls = self.run_runner([dict(stdout=body(empty)), dict(stdout=unwritable)])
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((tmp / "out.txt.result.json").exists())
        self.assertEqual(dc.observe("grok", tmp)["models"], None)

    def test_non_json_output_is_unchanged(self):
        result, tmp, calls = self.run_runner([dict(stdout="Error: something broke\n", rc=2)])
        self.assertEqual(result.returncode, 2)
        self.assertEqual((tmp / "out.txt").read_bytes(), b"Error: something broke\n")
        self.assertFalse((tmp / "out.txt.result.json").exists())


FAKE_DISPATCH_GROK = r"""#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
argv = sys.argv[1:]
if argv == ["--version"]:
    print("grok 1.0.0 (fixture)")
    sys.exit(0)
model = argv[argv.index("--model") + 1]
with Path(FIXTURE_TRACE_PATH).open("a") as out:
    print(argv[argv.index("--output-format") + 1], model, file=out)
billed = os.environ.get("FIXTURE_DISPATCH_MODEL") or model
print(json.dumps({"text": "5", "stopReason": "end_turn", "modelUsage": {billed: {}}}))
"""


class GrokDispatchEndToEndTests(sel.SelectorFixture, unittest.TestCase):
    """dispatch.sh -> run-grok.sh (fake CLI) -> dispatch_confirmation, against a full offline host."""

    offline_dispatch_environment = sel.ExplicitSelectorReprobeTests.offline_dispatch_environment
    overlay = sel.ExplicitSelectorReprobeTests.overlay

    def test_a_grok_dispatch_confirms_its_row_or_withholds_another_models_answer(self):
        env, network_attempts, trace = self.offline_dispatch_environment()
        self.bins["grok"].write_text(FAKE_DISPATCH_GROK.replace("FIXTURE_TRACE_PATH", repr(str(trace))))
        build = subprocess.run([sys.executable, str(REPO / "scripts/lib/build_overlay.py"),
                                "--root", str(self.sweep_root)], env=env, capture_output=True, text=True, timeout=20)
        self.assertEqual(build.returncode, 0, build.stderr)
        self.live.write_bytes((self.sweep_root / self.live.name).read_bytes())
        rows = sorted((m for m in self.overlay()["mappings"] if m["identity"]["vendor"] == "grok"
                       and m["runtime_effort"]), key=lambda m: m["config_id"])
        good, bad = rows[0], rows[1]

        def dispatch(mapping, **extra):
            command = ["bash", str(REPO / "scripts/dispatch.sh"), "--target-config", mapping["config_id"],
                       "--transport-overlay", str(self.live), "--timeout", "30", "--mode", "advise",
                       "--vendor", "grok", "--model", mapping["runtime_model"],
                       "--effort", mapping["runtime_effort"], "consult", "What is 2 plus 3?"]
            result = subprocess.run(command, env=dict(env, **extra), cwd=self.base,
                                    capture_output=True, text=True, timeout=60)
            return result, max((self.home / "jobs").iterdir(), key=lambda p: p.name)

        first, job = dispatch(good)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual((job / "out.txt").read_bytes(), b"5\n")
        ledger = [json.loads(line) for line in
                  (self.home / "dispatch-confirmation" / "ledger.jsonl").read_text().splitlines()]
        self.assertEqual([(r["config_id"], r["status"], r["evidence_tier"]) for r in ledger],
                         [(good["config_id"], "match", "billed-model")])

        second, job = dispatch(bad, FIXTURE_DISPATCH_MODEL="grok-other-fixture")
        self.assertNotEqual(second.returncode, 0)
        self.assertEqual((job / "exit").read_text().strip(), "1")
        self.assertEqual((job / "out.txt.withheld").read_bytes(), b"5\n")
        self.assertIn("grok-other-fixture", (job / "out.txt").read_text())
        with patch.dict(os.environ, {"OMNILANE_HOME": str(self.home)}):
            self.assertIn(bad["config_id"], dc.mismatches())
        third, _ = dispatch(bad)
        self.assertNotEqual(third.returncode, 0)
        self.assertEqual([line.split()[0] for line in trace.read_text().splitlines()], ["json", "json"],
                         "the refused row must not reach the CLI")
        self.assertFalse(network_attempts.exists())


if __name__ == "__main__":
    unittest.main()
