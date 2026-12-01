"""Review follow-ups for dispatch confirmation: helper failures, status sets, ledger digest, messages."""
import offline_env  # noqa: F401
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts/lib"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dispatch_confirmation as dc  # noqa: E402
import grok_json_output  # noqa: E402
from test_dispatch_confirmation import JobFixture  # noqa: E402
import test_grok_dispatch_confirmation as grok_tests  # noqa: E402
import test_doctor_diagnostics as diagnostics  # noqa: E402

SCRIPT = str(REPO / "scripts/lib/dispatch_confirmation.py")
GOOD = dict(result="ok", modelUsage={"claude-sonnet-5-5": {}})
WRONG = dict(result="ok", modelUsage={"claude-haiku-5-5": {}})


class HelperFailureTests(JobFixture):
    """F7: a broken helper never blocks a job, and doctor can see that it broke."""

    def cli(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *map(str, args)], capture_output=True, text=True)

    def broken_job(self):
        job = self.job(result=GOOD)
        (job / "aa-transport-overlay.json").write_text("[]")  # makes the helper itself raise
        return job

    def test_a_helper_failure_delivers_the_job_and_leaves_a_warning_for_doctor(self):
        job = self.broken_job()
        result = self.cli("record", job, 0)
        self.assertEqual(result.returncode, 0, "a broken helper must not withhold the answer")
        self.assertIn("confirmation skipped (AttributeError)", result.stderr)
        overlay_path = self.root / "overlay.json"
        overlay_path.write_text((self.job(result=GOOD) / "aa-transport-overlay.json").read_text())
        state = self.cli("status", overlay_path)
        self.assertEqual(state.returncode, 1, "doctor turns rc 1 into WARN")
        self.assertIn("dispatch confirmation itself failed for claude (AttributeError)", state.stdout)
        self.assertIn(job.name, state.stdout)
        self.assertEqual(dc.mismatches(), {}, "a helper failure refuses nothing")
        # The next judgment for that vendor clears the warning.
        self.assertEqual(self.cli("record", self.job(result=GOOD), 0).returncode, 0)
        state = self.cli("status", overlay_path)
        self.assertNotIn("itself failed", state.stdout)
        self.assertEqual(state.returncode, 0)

    def test_a_skipped_job_does_not_clear_the_warning(self):
        self.cli("record", self.broken_job(), 0)
        self.assertEqual(self.cli("record", self.job(result=GOOD), 1).returncode, 0)  # failed job: not judged
        self.assertEqual([f["vendor"] for f in dc.failures()], ["claude"])


class StatusSetTests(JobFixture):
    def test_a_refused_row_is_never_listed_as_confirmed(self):
        # F3: confirmed first, refused later under the same pin.
        match = self.job(result=GOOD)
        self.assertEqual(dc.record(match, 0)[0], dc.MATCH)
        self.assertEqual(dc.record(self.job(result=WRONG), 0)[0], dc.MISMATCH)
        overlay = json.loads((match / "aa-transport-overlay.json").read_text())
        state = dc.status(overlay)["claude"]
        self.assertEqual((state["confirmed"], state["mismatched"]), ([], ["claude/sonnet-high"]))

    def test_a_ledger_line_whose_digest_no_longer_matches_confirms_nothing(self):
        # F2: the status stays "match"; only a field the digest covers changes.
        match = self.job(result=GOOD)
        dc.record(match, 0)
        ledger = dc.store() / "ledger.jsonl"
        entry = json.loads(ledger.read_text())
        entry["job_id"] = "forged"
        ledger.write_text(json.dumps(entry) + "\n")
        self.assertEqual(entry["status"], dc.MATCH)
        overlay = json.loads((match / "aa-transport-overlay.json").read_text())
        self.assertEqual(dc.status(overlay)["claude"]["confirmed"], [])
        self.assertEqual(dc.ledger(), [])


class MessageTests(JobFixture):
    def test_a_recorded_refusal_with_an_unwritten_ledger_line_says_so(self):
        # F10
        job = self.job(result=WRONG)
        (dc.store() / "ledger.jsonl").mkdir(parents=True)
        status, message = dc.record(job, 0)
        self.assertEqual(status, dc.MISMATCH)
        self.assertIn("the row is refused", message)
        self.assertIn("The refusal was recorded, but its ledger line could not be written", message)
        self.assertNotIn("this result was not recorded", message)

    def test_a_record_named_star_is_reported_as_a_stray_record_not_an_unlistable_store(self):
        # F11: the row refusal stays fail-closed; only the reason text changes.
        job = self.job(result=GOOD)
        directory = dc.store() / "mismatch"
        directory.mkdir(parents=True)
        (directory / "%2A.json").write_text("{}")
        self.assertIn(dc.UNREADABLE, dc.mismatches())
        overlay = json.loads((job / "aa-transport-overlay.json").read_text())
        report = dc.status(overlay)
        line = " ".join(dc.describe(report))
        self.assertIn("is a refusal record named '*'", line)
        self.assertIn("%2A.json", line)
        self.assertNotIn("cannot list", line)
        self.assertEqual(report["claude"]["mismatched"], ["claude/sonnet-high"])


class GrokStoppedTests(grok_tests.GrokRunnerTests):
    """Item 2: exit 143 is a stop, not a timeout, and is not retried either."""

    def test_a_stopped_call_says_stopped_and_is_not_retried(self):
        result, tmp, calls = self.run_runner([dict(stdout="", rc=143)], attempts=3)
        self.assertEqual(result.returncode, 143)
        self.assertEqual(len(calls), 1)
        log = (tmp / "out.txt.stderr.log").read_text()
        self.assertIn("grok call was stopped (exit 143); not retried", log)
        self.assertNotIn("timed out", log)
        self.assertNotIn("produced no output", log)


# Run only the new test above, not the inherited GrokRunnerTests methods again.
for _name in [n for n in dir(grok_tests.GrokRunnerTests) if n.startswith("test_")]:
    setattr(GrokStoppedTests, _name, None)


class DoctorHelperCannotRunTests(diagnostics.DoctorDiagnosticsTests):
    """Item 4: a helper that cannot even start writes no failure record; doctor still warns."""

    def broken_repo(self):
        holder = tempfile.TemporaryDirectory(prefix="omnilane-broken-helper-")
        self.addCleanup(holder.cleanup)
        repo = Path(holder.name)
        (repo / "scripts/lib").mkdir(parents=True)
        for entry in REPO.iterdir():
            if entry.name not in (".git", "scripts"):
                (repo / entry.name).symlink_to(entry)
        for entry in (REPO / "scripts").iterdir():
            if entry.name != "lib":
                (repo / "scripts" / entry.name).symlink_to(entry)
        for entry in (REPO / "scripts/lib").iterdir():
            if entry.name != "dispatch_confirmation.py":
                (repo / "scripts/lib" / entry.name).symlink_to(entry)
        helper = (REPO / "scripts/lib/dispatch_confirmation.py").read_text()
        (repo / "scripts/lib/dispatch_confirmation.py").write_text("this line is not python\n" + helper)
        return repo

    def test_doctor_warns_when_the_helper_cannot_run(self):
        self.doctor_env["OMNILANE_DOCTOR_REPO"] = str(self.broken_repo())
        result = self.doctor("omnilane doctor")
        text = result.stdout + result.stderr
        self.assertIn("dispatch confirmation helper could not run (exit 1)", text)
        self.assertEqual(self.calls, [])


# Run only the new test above, not the inherited doctor tests again.
for _name in [n for n in dir(diagnostics.DoctorDiagnosticsTests) if n.startswith("test_")]:
    setattr(DoctorHelperCannotRunTests, _name, None)


class SplitLeftoverTests(unittest.TestCase):
    def test_a_failed_split_leaves_no_text_file(self):
        # Item 3: a lone surrogate cannot be written as UTF-8 text.
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        out = Path(holder.name) / "out.txt.tmp"
        raw = Path(holder.name) / "out.txt.result.json"
        out.write_text('{"text": "\\ud800", "modelUsage": {"grok-4.7": {}}}\n')
        with self.assertRaises(UnicodeEncodeError):
            grok_json_output.split(out, raw, 0)
        self.assertEqual(sorted(p.name for p in Path(holder.name).iterdir()), ["out.txt.tmp"])
        self.assertTrue(out.read_text().startswith('{"text"'))


if __name__ == "__main__":
    unittest.main()
