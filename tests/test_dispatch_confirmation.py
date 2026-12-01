"""Dispatch-time model confirmation: judgment, ledger, mismatch refusal, Claude output split."""
import offline_env  # noqa: F401
import json
import multiprocessing
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts/lib"))
import claude_json_output  # noqa: E402
import dispatch_confirmation as dc  # noqa: E402
import tool_carry  # noqa: E402


def _append_many(root, count):
    for index in range(count):
        dc.append(dict(recorded_at=dc._now(), job_id=f"j{os.getpid()}-{index}", config_id="claude/x",
                       vendor="claude", requested_model="m", status=dc.MATCH, observed_models=["m"],
                       evidence_tier="billed-model", source="t", cli_sha256="a", verified_at=None),
                  Path(root))


class JobFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.home = self.root / "home"
        env = patch.dict(os.environ, {"OMNILANE_HOME": str(self.home)})
        env.start()
        self.addCleanup(env.stop)

    def job(self, vendor="claude", model="claude-sonnet-5-5", effort="high", *, pending=True,
            result=None, events=None, cid="claude/sonnet-high", scores=None):
        job = self.root / f"job-{len(list(self.root.glob('job-*')))}"
        job.mkdir()
        (job / "meta.json").write_text(json.dumps(dict(vendor=vendor, model=model, effort=effort)))
        overlay = dict(evidence=[dict(path=f"/bin/{vendor}", sha256="newpin", vendor=vendor),
                                 dict(path=f"/r/run-{vendor}.sh", sha256="runner", vendor=vendor)],
                       mappings=[dict(config_id=cid, identity=dict(vendor=vendor), runtime_model=model,
                                      runtime_effort=effort, verified_at="2026-11-30T00:00:00+00:00")])
        if pending:
            overlay["dispatch_confirmation"] = {vendor: dict(since="2026-12-01T00:00:00+00:00",
                                                             reason="cli-changed", cli_sha256="newpin",
                                                             config_ids=[cid])}
        (job / "aa-transport-overlay.json").write_text(json.dumps(overlay))
        (job / "aa-registry.json").write_text(json.dumps(dict(scored_configs=[
            dict(vendor=vendor, model=m, score=s) for m, s in (scores or {}).items()])))
        if result is not None:
            (job / "out.txt.result.json").write_text(json.dumps(result))
        if events is not None:
            (job / "out.txt.events.jsonl").write_text("\n".join(json.dumps(e) for e in events) + "\n")
        (job / "out.txt").write_text("answer\n")
        return job


class JudgmentTests(JobFixture):
    def test_requested_model_present_is_a_match_and_helper_models_are_recorded(self):
        job = self.job(result=dict(result="ok", modelUsage={"claude-sonnet-5-5": {}, "claude-haiku-5-5": {}}),
                       scores={"claude-sonnet-5-5": 50, "claude-haiku-5-5": 30})
        self.assertEqual(dc.record(job, 0)[0], dc.MATCH)
        entry = dc.ledger()[-1]
        self.assertEqual((entry["status"], entry["extra_models"]), ("match", ["claude-haiku-5-5"]))
        self.assertEqual(dc.mismatches(), {})

    def test_a_different_model_fails_the_row_and_withholds_the_answer(self):
        job = self.job(result=dict(result="ok", modelUsage={"claude-haiku-5-5": {}}))
        status, message = dc.record(job, 0)
        self.assertEqual(status, dc.MISMATCH)
        self.assertIn("withheld", message)
        self.assertIn("claude/sonnet-high", dc.mismatches())

    def test_a_higher_scored_extra_model_withholds_but_does_not_fail_the_row(self):
        job = self.job(result=dict(result="ok", modelUsage={"claude-sonnet-5-5": {}, "claude-opus-5-5": {}}),
                       scores={"claude-sonnet-5-5": 50, "claude-opus-5-5": 70})
        status, _ = dc.record(job, 0)
        self.assertEqual(status, dc.CEILING)
        self.assertEqual(dc.mismatches(), {})
        self.assertEqual(dc.ledger()[-1]["higher_models"], ["claude-opus-5-5"])

    def test_no_model_information_is_never_a_match(self):
        job = self.job(result=dict(result="ok"))
        status, message = dc.record(job, 0)
        self.assertEqual(status, dc.UNKNOWN)
        self.assertIn("pending confirmation", message)
        self.assertEqual(dc.status(json.loads((job / "aa-transport-overlay.json").read_text()))
                         ["claude"]["pending"], ["claude/sonnet-high"])

    def test_no_model_information_on_a_settled_row_stays_quiet(self):
        job = self.job(result=dict(result="ok"), pending=False)
        self.assertEqual(dc.record(job, 0), (dc.UNKNOWN, ""))

    def test_environment_failures_record_nothing(self):
        job = self.job(result=dict(result="usage limit", is_error=True, modelUsage={"x": {}}))
        self.assertEqual(dc.record(job, 0)[0], "skipped")
        self.assertEqual(dc.record(self.job(result=dict(result="ok", modelUsage={"x": {}})), 1)[0], "skipped")
        self.assertEqual(dc.ledger(), [])

    def test_thread_events_are_read_like_single_shot_json(self):
        job = self.job(events=[dict(type="system"), dict(type="result", result="ok",
                                                         modelUsage={"claude-sonnet-5-5": {}})])
        self.assertEqual(dc.record(job, 0)[0], dc.MATCH)

    def test_a_job_without_a_mapped_row_is_skipped(self):
        job = self.job(cid="claude/other", model="claude-x")
        (job / "aa-transport-overlay.json").unlink()
        self.assertEqual(dc.record(job, 0)[0], "skipped")

    def test_grok_without_a_kept_json_object_stays_pending(self):
        # An older runner (plain output) leaves no json object; see test_grok_dispatch_confirmation.
        job = self.job(vendor="grok", model="grok-4.7", effort="low", cid="grok/4-7-low")
        self.assertEqual(dc.record(job, 0)[0], dc.UNKNOWN)

    def test_gemini_reads_the_recorded_app_root(self):
        job = self.job(vendor="gemini", model="gemini-3.8-flash-low", effort="low", cid="gemini/flash-low")
        app = self.root / "agy-app" / "job-v1-advise-x"
        (app / "log").mkdir(parents=True)
        (job / "out.txt.agy-app-root").write_text(str(app) + "\n")
        (app / "log" / "cli-1.log").write_text("Resolving model gemini-3.8-flash-low\n")
        self.assertEqual(dc.record(job, 0)[0], dc.MATCH)
        (app / "log" / "cli-1.log").write_text("Resolving model gemini-3.8-pro-high\n")
        self.assertEqual(dc.record(job, 0)[0], dc.MISMATCH)

    def test_codex_without_a_rollout_stays_pending(self):
        job = self.job(vendor="codex", model="gpt-6-luna", effort="low", cid="codex/luna-low")
        (job / "out.txt.progress.log").write_text(json.dumps(dict(type="thread.started", thread_id="t-1")) + "\n")
        with patch.dict(os.environ, {"CODEX_HOME": str(self.root / "codex")}):
            self.assertEqual(dc.record(job, 0)[0], dc.UNKNOWN)
            rollout = self.root / "codex" / "sessions" / "2026" / "rollout-x-t-1.jsonl"
            rollout.parent.mkdir(parents=True)
            rollout.write_text(json.dumps(dict(payload=dict(model="gpt-6-luna"))) + "\n")
            self.assertEqual(dc.record(job, 0)[0], dc.MATCH)


class StoreTests(JobFixture):
    def test_a_confirmation_counts_only_for_the_carried_pin(self):
        job = self.job(result=dict(result="ok", modelUsage={"claude-sonnet-5-5": {}}))
        dc.record(job, 0)
        overlay = json.loads((job / "aa-transport-overlay.json").read_text())
        self.assertEqual(dc.status(overlay)["claude"]["confirmed"], ["claude/sonnet-high"])
        overlay["dispatch_confirmation"]["claude"]["cli_sha256"] = "another-update"
        self.assertEqual(dc.status(overlay)["claude"]["confirmed"], [])

    def test_a_damaged_ledger_line_falls_back_to_pending(self):
        job = self.job(result=dict(result="ok", modelUsage={"claude-sonnet-5-5": {}}))
        dc.record(job, 0)
        ledger = dc.store() / "ledger.jsonl"
        ledger.write_text(ledger.read_text().replace('"match"', '"matcH"'))
        overlay = json.loads((job / "aa-transport-overlay.json").read_text())
        self.assertEqual(dc.status(overlay)["claude"]["pending"], ["claude/sonnet-high"])
        ledger.write_text("{not json\n")
        self.assertEqual(dc.ledger(), [])

    def test_an_unreadable_mismatch_record_still_refuses_its_row(self):
        path = dc.mismatch_path("claude/sonnet-high")
        path.parent.mkdir(parents=True)
        path.write_text("garbage")
        found = dc.mismatches()
        self.assertIsNone(found["claude/sonnet-high"])
        self.assertTrue(dc.refused("claude/sonnet-high", "2030-01-01T00:00:00+00:00", found))

    def test_only_a_newer_probe_lifts_a_mismatch(self):
        job = self.job(result=dict(result="ok", modelUsage={"claude-haiku-5-5": {}}))
        dc.record(job, 0)
        found = dc.mismatches()
        before = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        after = (datetime.now(timezone.utc) + timedelta(seconds=5)).isoformat()
        self.assertTrue(dc.refused("claude/sonnet-high", before, found))
        self.assertTrue(dc.refused("claude/sonnet-high", None, found))
        self.assertFalse(dc.refused("claude/sonnet-high", after, found))

    def test_concurrent_jobs_append_whole_lines(self):
        context = multiprocessing.get_context("fork")
        workers = [context.Process(target=_append_many, args=(str(self.home), 100)) for _ in range(2)]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join()
        self.assertEqual(len(dc.ledger()), 200)

    def test_a_mismatch_wins_over_a_concurrent_match(self):
        match = self.job(result=dict(result="ok", modelUsage={"claude-sonnet-5-5": {}}))
        wrong = self.job(result=dict(result="ok", modelUsage={"claude-haiku-5-5": {}}))
        dc.record(wrong, 0)
        dc.record(match, 0)
        overlay = json.loads((match / "aa-transport-overlay.json").read_text())
        state = dc.status(overlay)["claude"]
        self.assertEqual(state["mismatched"], ["claude/sonnet-high"])
        self.assertEqual(state["pending"], [])

    def test_cli_record_withholds_only_on_mismatch(self):
        good = self.job(result=dict(result="ok", modelUsage={"claude-sonnet-5-5": {}}))
        bad = self.job(result=dict(result="ok", modelUsage={"claude-haiku-5-5": {}}))
        script = str(REPO / "scripts/lib/dispatch_confirmation.py")
        env = dict(os.environ)
        self.assertEqual(subprocess.run([sys.executable, script, "record", str(good), "0"], env=env).returncode, 0)
        self.assertEqual(subprocess.run([sys.executable, script, "record", str(bad), "0"], env=env,
                                        capture_output=True).returncode, 3)
        broken = self.root / "nothing-here"
        self.assertEqual(subprocess.run([sys.executable, script, "record", str(broken), "0"], env=env).returncode, 0)


class UnwritableAndUnreadableStoreTests(JobFixture):
    def lock(self, path, mode):
        path.mkdir(parents=True, exist_ok=True)
        os.chmod(path, mode)
        self.addCleanup(os.chmod, path, 0o700)

    def test_a_mismatch_is_withheld_even_when_nothing_can_be_recorded(self):
        job = self.job(result=dict(result="ok", modelUsage={"claude-haiku-5-5": {}}))
        self.lock(dc.store(), 0o500)
        status, message = dc.record(job, 0)
        self.assertEqual(status, dc.MISMATCH)
        self.assertIn("NOT marked refused", message)
        self.assertNotIn("the row is refused", message)
        self.assertIn("withheld", message)
        script = str(REPO / "scripts/lib/dispatch_confirmation.py")
        run = subprocess.run([sys.executable, script, "record", str(job), "0"], env=dict(os.environ),
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 3, run.stderr)

    def test_a_ceiling_breach_is_withheld_even_when_nothing_can_be_recorded(self):
        job = self.job(result=dict(result="ok", modelUsage={"claude-sonnet-5-5": {}, "claude-opus-5-5": {}}),
                       scores={"claude-sonnet-5-5": 50, "claude-opus-5-5": 70})
        self.lock(dc.store(), 0o500)
        self.assertEqual(dc.record(job, 0)[0], dc.CEILING)

    def test_a_refusal_file_written_before_the_ledger_still_refuses(self):
        job = self.job(result=dict(result="ok", modelUsage={"claude-haiku-5-5": {}}))
        (dc.store() / "ledger.jsonl").mkdir(parents=True)  # the ledger cannot be opened
        status, message = dc.record(job, 0)
        self.assertEqual(status, dc.MISMATCH)
        self.assertIn("the row is refused", message)
        self.assertIn("claude/sonnet-high", dc.mismatches())

    def test_an_unlistable_store_refuses_every_row_and_status_says_why(self):
        overlay = json.loads((self.job(result=dict(result="ok")) / "aa-transport-overlay.json").read_text())
        script = str(REPO / "scripts/lib/dispatch_confirmation.py")
        path = self.root / "overlay.json"
        path.write_text(json.dumps(overlay))
        for label, target, mode in (("mismatch 000", "mismatch", 0o000),
                                    ("parent 000", "", 0o000),
                                    ("mismatch 0300", "mismatch", 0o300)):
            with self.subTest(label):
                directory = dc.store() / target if target else dc.store()
                (dc.store() / "mismatch").mkdir(parents=True, exist_ok=True)
                os.chmod(directory, mode)
                try:
                    found = dc.mismatches()
                    self.assertEqual(found, {dc.UNREADABLE: None})
                    self.assertTrue(dc.refused("any/row", "2030-01-01T00:00:00+00:00", found))
                    state = dc.status(overlay)
                    self.assertEqual(state["claude"]["mismatched"], ["claude/sonnet-high"])
                    self.assertIn("_store_unreadable", state)
                    run = subprocess.run([sys.executable, script, "status", str(path)], env=dict(os.environ),
                                         capture_output=True, text=True)
                    self.assertEqual(run.returncode, 1, run.stderr)
                    self.assertIn("cannot list", run.stdout)
                    self.assertNotIn("answered with another model", run.stdout)
                finally:
                    os.chmod(directory, 0o700)
        self.assertEqual(dc.mismatches(), {})  # a readable, empty store refuses nothing


class ClaudeOutputTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name) / "out.txt.tmp"
        self.raw = Path(self.tmp.name) / "out.txt.result.json"

    def test_result_text_matches_text_mode_and_raw_json_is_kept_private(self):
        body = json.dumps(dict(type="result", result="第一行\nsecond", modelUsage={"m": {}}))
        self.out.write_text(body)
        claude_json_output.split(self.out, self.raw)
        self.assertEqual(self.out.read_bytes(), "第一行\nsecond\n".encode())
        self.assertEqual(self.raw.read_text(), body)
        self.assertEqual(self.raw.stat().st_mode & 0o777, 0o600)

    def test_error_results_keep_their_text(self):
        self.out.write_text(json.dumps(dict(is_error=True, result="Claude AI usage limit reached|1")))
        claude_json_output.split(self.out, self.raw)
        self.assertEqual(self.out.read_text(), "Claude AI usage limit reached|1\n")

    def test_anything_else_is_left_byte_for_byte(self):
        for body in (b"plain crash text\n", b"", b"[1, 2]", b'{"result": 5}'):
            self.out.write_bytes(body)
            claude_json_output.split(self.out, self.raw)
            self.assertEqual(self.out.read_bytes(), body)
            self.assertFalse(self.raw.exists())


FAKE_JSON_CLAUDE = r"""#!/usr/bin/env python3
import json, os, sys
body = os.environ["FAKE_CLAUDE_BODY"]
sys.stdout.write(body)
sys.exit(int(os.environ.get("FAKE_CLAUDE_RC", "0")))
"""


class ClaudeRunnerTests(unittest.TestCase):
    """run-claude.sh single shot: out.txt text and exit code as text mode gave them."""

    def run_runner(self, body, rc=0):
        from offline_env import fixture_environment_with_isolated_tools
        holder = tempfile.TemporaryDirectory(prefix="omnilane-cj-")
        self.addCleanup(holder.cleanup)
        tmp = Path(holder.name)
        fake = tmp / "fake-claude"
        fake.write_text(FAKE_JSON_CLAUDE)
        fake.chmod(0o755)
        prompt = tmp / "prompt"
        prompt.write_text("task\n")
        env = fixture_environment_with_isolated_tools(self)
        env.update(CLAUDE_BIN=str(fake), OMNILANE_REPO=str(REPO), OMNILANE_TIMEOUT="5",
                   FAKE_CLAUDE_BODY=body, FAKE_CLAUDE_RC=str(rc))
        for key in ("OMNILANE_INBOX", "OMNILANE_THREAD_MODE", "OMNILANE_THREAD_ID"):
            env.pop(key, None)
        result = subprocess.run(["/bin/bash", str(REPO / "scripts/runners/run-claude.sh"), "advise",
                                 str(tmp), "claude-sonnet-5-5", "-", str(prompt), str(tmp / "out.txt")],
                                env=env, text=True, capture_output=True, timeout=60)
        return result, tmp

    def test_success_writes_the_answer_text_and_keeps_model_usage(self):
        body = json.dumps(dict(type="result", is_error=False, result="hello\nworld",
                               modelUsage={"claude-sonnet-5-5": {}}))
        result, tmp = self.run_runner(body)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((tmp / "out.txt").read_bytes(), b"hello\nworld\n")
        self.assertEqual((tmp / "out.txt.result.json").read_text(), body)
        self.assertEqual((tmp / "out.txt.result.json").stat().st_mode & 0o777, 0o600)

    def test_a_provider_error_keeps_its_exit_code_and_text(self):
        body = json.dumps(dict(type="result", is_error=True, result="Claude AI usage limit reached|1"))
        result, tmp = self.run_runner(body, rc=1)
        self.assertEqual(result.returncode, 1)
        self.assertEqual((tmp / "out.txt").read_text(), "Claude AI usage limit reached|1\n")

    def test_non_json_output_is_unchanged(self):
        result, tmp = self.run_runner("Error: something broke\n", rc=2)
        self.assertEqual(result.returncode, 2)
        self.assertEqual((tmp / "out.txt").read_bytes(), b"Error: something broke\n")
        self.assertFalse((tmp / "out.txt.result.json").exists())


class CarryUnitTests(unittest.TestCase):
    def test_reasons(self):
        entry = dict(cli="/x", drifted=True, cli_changed=True, reasons=["x changed"])
        self.assertEqual(tool_carry.reason("claude", entry, True), "cli-changed")
        entry = dict(cli="/x", drifted=True, cli_changed=False, reasons=["run-claude.sh changed"],
                     engine_reprobe_ids=["claude/a"])
        self.assertEqual(tool_carry.reason("claude", entry, True), "runner-changed+engine-changed")
        self.assertEqual(tool_carry.reason("claude", entry, False), "runner-changed")
        self.assertIsNone(tool_carry.reason("claude", dict(entry, reasons=["the overlay pins no executable for this vendor"]), True))
        self.assertIsNone(tool_carry.reason("claude", dict(cli="/x", drifted=True, cli_changed=False,
                                                           reasons=["1 configuration(s) never probed"]), True))

    def test_retain_drops_reprobed_rows_and_other_pins(self):
        overlay = {"dispatch_confirmation": {"claude": dict(cli_sha256="p", config_ids=["a", "b"]),
                                             "grok": dict(cli_sha256="q", config_ids=["g"])}}
        staged = dict(evidence=[dict(vendor="claude", path="/c/claude", sha256="p"),
                                dict(vendor="grok", path="/g/grok", sha256="other")],
                      mappings=[dict(config_id=c) for c in ("a", "b", "g")])
        tool_carry.retain(staged, overlay, {"claude": ["a"]})
        self.assertEqual(staged["dispatch_confirmation"], {"claude": dict(cli_sha256="p", config_ids=["b"])})


if __name__ == "__main__":
    unittest.main()
