"""Grok's hook load note alone on stderr does not fail a probe; everything else does."""
import offline_env  # Activate suite isolation for direct file execution.

import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/lib"))
import build_overlay
import probe
import probe_failure
import probe_sweep
import transport_compat

TOKEN = probe_sweep.TOKENS["grok"]
NOTE = "Hooks loaded with 6 errors. See /hooks or grok inspect.\n"


def answer(model, text=TOKEN):
    return json.dumps({"text": text, "modelUsage": {model: {}}})


class GrokHookNoteTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.entry = probe_sweep.plan("grok")[0]
        self.command = probe_sweep.command("grok", self.entry["model"], self.entry["effort"])

    def run_cli(self, stderr, *, text=TOKEN, exit_code=0, model=None, vendor="grok", stdout=None):
        """Run the production probe against a stand-in for the CLI."""
        script = ("import sys; sys.stdout.write(sys.argv[1]); sys.stderr.write(sys.argv[2]); "
                  "sys.exit(int(sys.argv[3]))")
        popen = probe.subprocess.Popen

        def start(argv, **options):
            printed = answer(model or self.entry["model"], text) if stdout is None else stdout
            return popen([sys.executable, "-c", script, printed, stderr, str(exit_code)], **options)

        options = dict(root=self.root, vendor="agy" if vendor == "gemini" else vendor,
                       expected_token=TOKEN, app_root=None)
        with patch.object(probe.subprocess, "Popen", start):
            return probe_failure.probe_with_answer_retry(
                vendor, self.entry["name"], self.command, options, set(), lambda line: None)

    def saved(self, suffix):
        return (self.root / "evidence" / f"{self.entry['name']}.{suffix}").read_text()

    def test_note_with_the_right_answer_passes_and_stays_in_the_evidence(self):
        for note in (NOTE, NOTE.rstrip("\n"), NOTE.replace("6 errors", "1 error"),
                     NOTE.replace("6 errors", "12 errors")):
            with self.subTest(note=note):
                record = self.run_cli(note)
                self.assertEqual((record["verdict"], record["observed_model"], record["evidence_tier"]),
                                 ("pass", self.entry["model"], "billed-model"))
                self.assertIn(note.strip(), record["verdict_reason"])
                self.assertNotIn("last_failed_at", record)
                self.assertEqual(json.loads(self.saved("json")), record)
                self.assertEqual(self.saved("stderr"), note)

    def test_any_other_stderr_still_fails(self):
        for stderr in (NOTE + "warning: something else\n", "warning: something else\n" + NOTE, NOTE + NOTE,
                       NOTE + "\n", " " + NOTE, NOTE.replace("6", "0"), NOTE.replace("6", "many"),
                       NOTE.replace("6 errors", "1 errors"), "Hooks loaded with 6 errors.\n"):
            with self.subTest(stderr=stderr):
                record = self.run_cli(stderr)
                self.assertEqual(record["verdict"], "fail")
                self.assertTrue(record["verdict_reason"].startswith("unexpected-stderr"))

    def test_note_does_not_excuse_a_wrong_answer_exit_code_or_model(self):
        for options in (dict(text="something else"), dict(exit_code=1), dict(model="some-other-model")):
            with self.subTest(**options):
                self.assertEqual(self.run_cli(NOTE, **options)["verdict"], "fail")
                self.assertEqual(json.loads(self.saved("json"))["verdict"], "fail")

    def test_note_needs_a_billed_model_and_the_token_in_the_parsed_answer(self):
        billed = {self.entry["model"]: {}}
        for name, stdout in {
                "no billed model": json.dumps({"text": TOKEN}),
                "empty usage": json.dumps({"text": TOKEN, "modelUsage": {}}),
                "wrong model": answer("some-other-model"),
                "wrong model after a note on stdout": NOTE + answer("some-other-model"),
                "note on stdout": NOTE + answer(self.entry["model"]),
                "token only in an echoed prompt": json.dumps(
                    {"text": "bad", "prompt": f"Reply with {TOKEN}", "modelUsage": billed}),
                "token only in the thought": json.dumps({"text": "bad", "thought": TOKEN, "modelUsage": billed}),
                "no answer text": json.dumps({"prompt": TOKEN, "modelUsage": billed}),
                "answer is no text": json.dumps({"text": [TOKEN], "modelUsage": billed}),
                "plain text": TOKEN}.items():
            with self.subTest(name):
                self.assertEqual(self.run_cli(NOTE, stdout=stdout)["verdict"], "fail")
                self.assertEqual(json.loads(self.saved("json"))["verdict"], "fail")
                record = dict(command=self.command, exit_code=0, timed_out=False)
                (self.root / "evidence" / f"{self.entry['name']}.json").write_text(json.dumps(record))
                self.assertEqual(probe_failure.judge(self.root, self.entry, "grok", self.command, TOKEN,
                                                     legacy=True)[1][0], "fail")

    def test_note_from_another_vendor_is_not_accepted(self):
        self.assertEqual(self.run_cli(NOTE, vendor="gemini")["verdict"], "fail")
        record = dict(command=self.command, exit_code=0, timed_out=False)
        for vendor in ("claude", "codex", "agy", "gemini"):
            with self.subTest(vendor=vendor):
                verdict = ("fail", "unexpected-stderr: " + NOTE, None, "selector-only")
                self.assertIs(probe_failure.accept_hook_note(
                    verdict, record, answer(self.entry["model"]), NOTE, vendor, TOKEN), verdict)

    def test_timeout_is_not_accepted(self):
        verdict = ("fail", "timeout", None, "selector-only")
        self.assertIs(probe_failure.accept_hook_note(
            verdict, dict(command=self.command, exit_code=0, timed_out=True),
            answer(self.entry["model"]), NOTE, "grok", TOKEN), verdict)

    def test_later_checks_agree_and_a_recorded_failure_stays_one(self):
        self.run_cli(NOTE)
        judge = lambda: probe_failure.judge(self.root, self.entry, "grok", self.command, TOKEN)
        self.assertEqual(judge()[1][0], "pass")

        row = build_overlay.ROWS[self.entry["config_id"]]
        files = {suffix: {"path": str(self.root / "evidence" / f"{self.entry['name']}.{suffix}")}
                 for suffix in ("json", "stdout", "stderr")}
        check = lambda: transport_compat.checked_descriptor(
            row, transport_compat.selector_contract(row), files, json.loads(self.saved("json")))["verdict"]
        self.assertEqual(check(), "pass")

        # The record that a version without this rule has written.
        record = json.loads(self.saved("json"))
        record.update(verdict="fail", verdict_reason="unexpected-stderr: " + NOTE[:120])
        Path(files["json"]["path"]).write_text(json.dumps(record))
        self.assertEqual(judge()[1][:2], ("fail", record["verdict_reason"]))
        self.assertEqual(check(), "fail")

    def test_the_sweep_and_the_session_check_accept_the_note(self):
        def production(name, argv, *, root, vendor, expected_token, app_root=None):
            entry = next(e for e in probe_sweep.plan("grok") if e["name"] == name)
            evidence = root / "evidence"
            evidence.mkdir(parents=True, exist_ok=True)
            stdout = answer(entry["model"])
            record = dict(command=argv, exit_code=0, timed_out=False)
            record.update(zip(("verdict", "verdict_reason", "observed_model", "evidence_tier"),
                              probe.verdict(record, stdout, NOTE, vendor, expected_token)))
            for suffix, content in (("stdout", stdout), ("stderr", NOTE), ("json", json.dumps(record))):
                (evidence / f"{name}.{suffix}").write_text(content)
            return record

        with patch.object(probe_sweep.probe_module, "probe", production), \
                patch.dict(os.environ, {"OMNILANE_PROBE_ANY_SESSION": "1"}):
            result = probe_failure.run_sweep("grok", self.root, log=lambda line: None)
            self.assertIsNone(probe_failure.session_preflight("grok", self.root, self.entry))
        self.assertEqual((result["outcome"], result["failed"]), ("done", []))
        self.assertEqual(len(result["passed"]), len(probe_sweep.plan("grok")))


if __name__ == "__main__":
    unittest.main()
