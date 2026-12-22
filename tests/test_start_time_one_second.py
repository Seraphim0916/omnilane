"""On Linux two ps readings of one process can differ by a second; a reused PID must still be refused.

ps there adds the start ticks of a process to a boot time that the kernel moves when the
clock is stepped. The scripts run from a copy whose /proc is a directory of this test, and a
ps shim moves the start times it prints, so the Linux branch is covered on every system.
"""
import offline_env  # noqa: F401
import datetime
import json
import os
import shutil
import signal
import subprocess
import sys
import textwrap
import time
import unittest
from unittest.mock import patch

from test_c5_live_timeout_validation import live
from test_close_holder_early import start_time
from test_close_pid_identity import JOB_ID, ROOT, IdentityTestCase

sys.path.insert(0, str(ROOT / "scripts/lib"))
import caller_identity  # noqa: E402

BOOT = "0f0e0d0c-0b0a-4988-8776-655443322110"
OTHER_BOOT = "1f0e0d0c-0b0a-4988-8776-655443322110"
FORMAT = "%a %b %d %H:%M:%S %Y"


def moved(text, seconds):
    at = datetime.datetime.strptime(text, FORMAT) + datetime.timedelta(seconds=seconds)
    # ps pads the day with a space, strftime with a zero.
    return at.strftime("%a %b {:2d} %H:%M:%S %Y").format(at.day)


def stat_line(pid, ticks, parent=1):
    # A command name with spaces and ")" shifts every field for a reader that splits on spaces.
    return f"{pid} (a) b 7 (c)) S {parent} " + " ".join(["0"] * 17) + f" {ticks} 0 0\n"


class LinuxCase(IdentityTestCase):
    def setUp(self):
        super().setUp()
        self.proc = self.home / "proc"
        (self.proc / "sys/kernel/random").mkdir(parents=True)
        (self.proc / "sys/kernel/random/boot_id").write_text(BOOT + "\n")
        self.repo = self.home / "repo"
        self.repo.mkdir()
        for entry in ROOT.iterdir():
            if entry.name not in ("scripts", "bin", ".git", ".test-scratch"):
                (self.repo / entry.name).symlink_to(entry)
        for name in ("scripts", "bin"):  # Both find the root by their own path.
            shutil.copytree(ROOT / name, self.repo / name)
        self.point_at(self.proc)

    def point_at(self, proc):
        common = self.repo / "scripts/lib/common.sh"
        common.write_text((ROOT / "scripts/lib/common.sh").read_text().replace(
            "\nPROC_ROOT=/proc\n", f"\nPROC_ROOT='{proc}'\n"))

    def set_ticks(self, pid, ticks):
        (self.proc / str(pid)).mkdir(exist_ok=True)
        (self.proc / str(pid) / "stat").write_text(stat_line(pid, ticks))

    def jobs(self, *args, env=None, timeout=30):
        return subprocess.run(["/bin/bash", str(self.repo / "scripts/jobs.sh"), *args, JOB_ID],
                              env=env or self.env, capture_output=True, text=True, timeout=timeout,
                              stdin=subprocess.DEVNULL)

    def common(self, script, *args, env=None):
        return subprocess.run(["/bin/bash", "-c", 'source "$1"; ' + script, "probe",
                               str(self.repo / "scripts/lib/common.sh"), *args], env=env or self.env,
                              capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)

    def ps_moved_by(self, seconds, pid):
        """An environment whose ps prints another start time for this PID."""
        shims = self.home / "moved"
        shims.mkdir(exist_ok=True)
        text = moved(start_time(pid), seconds)
        (shims / "ps").write_text(f'#!/bin/bash\n[[ "$*" == "-o lstart= -p {pid}" ]] && {{ echo "{text}"; exit 0; }}\n'
                                  'exec /bin/ps "$@"\n')
        (shims / "ps").chmod(0o755)
        return dict(self.env, PATH=f"{shims}:{self.env['PATH']}")

    def record(self, pid):
        result = self.common('pid_file_start_time "$2"', str(pid))
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def recorded_job(self, name="pid", start=None):
        victim = self.victim()
        self.set_ticks(victim.pid, 4242)
        (self.job / f"{name}.start").write_text((start(victim.pid) if start else self.record(victim.pid)) + "\n")
        (self.job / name).write_text(f"{victim.pid}\n")
        return victim


class CancelTests(LinuxCase):
    def setUp(self):
        super().setUp()
        # Each victim leads a session of its own, as a supervised background worker does.
        (self.job / "supervised").write_text("1\n")

    def refused(self, victim, env=None):
        result = self.jobs("cancel", env=env)
        self.assertEqual((result.returncode, result.stdout),
                         (0, "not running (no live worker to cancel)\n"), result.stderr)
        self.assertIn("its start time differs", result.stderr)
        self.assert_alive(victim)

    def test_a_job_is_cancelled_when_ps_shows_another_second(self):
        for seconds in (1, -1, 90):  # The clock step can be of any size.
            with self.subTest(seconds=seconds):
                victim = self.recorded_job()
                result = self.jobs("cancel", env=self.ps_moved_by(seconds, victim.pid))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assert_killed_by(victim, signal.SIGTERM)
                (self.job / "exit").unlink()

    def test_a_reused_pid_in_the_same_second_is_not_signalled(self):
        victim = self.recorded_job()
        self.set_ticks(victim.pid, 4243)
        self.refused(victim)

    def test_the_same_ticks_after_another_boot_are_not_signalled(self):
        victim = self.recorded_job()
        (self.proc / "sys/kernel/random/boot_id").write_text(OTHER_BOOT + "\n")
        self.refused(victim)

    def test_an_exact_record_of_an_older_version_is_cancelled(self):
        victim = self.recorded_job(start=start_time)
        self.assertEqual(self.jobs("cancel").returncode, 0)
        self.assert_killed_by(victim, signal.SIGTERM)

    def test_a_record_of_an_older_version_one_second_off_is_not_proof(self):
        # The clock may have been stepped, or another process may have the PID.
        victim = self.recorded_job(start=start_time)
        for seconds in (1, -1):
            env = self.ps_moved_by(seconds, victim.pid)
            for command, code in (("cancel", 1), ("rm", 1), ("wait", 1), ("status", 0)):
                with self.subTest(seconds=seconds, command=command):
                    result = self.jobs(command, env=env)
                    self.assertEqual(result.returncode, code, result.stderr)
                    self.assertIn("one second away from the recorded one", result.stderr)
                    self.assertIn(f"kill -TERM {victim.pid}", result.stderr)
                    self.assertNotIn("ps is blocked", result.stderr)
                    if command == "status":
                        self.assertEqual(result.stdout, "unknown (start time one second off)\n")
                    self.assert_alive(victim)
                    self.assertTrue((self.job / "pid.start").exists())
                    self.assertFalse((self.job / "exit").exists())

    def test_the_json_answer_names_the_unclear_start_time(self):
        victim = self.recorded_job(start=start_time)
        result = subprocess.run(["/bin/bash", str(self.repo / "scripts/jobs.sh"), "--json", "cancel", JOB_ID],
                                env=self.ps_moved_by(1, victim.pid), capture_output=True, text=True, timeout=30,
                                stdin=subprocess.DEVNULL)
        answer = json.loads(result.stdout)
        self.assertEqual((result.returncode, answer["code"], answer["signal_sent"]), (1, "start-time-unclear", False))
        self.assert_alive(victim)

    def test_a_record_of_an_older_version_two_seconds_off_is_not_signalled(self):
        victim = self.recorded_job(start=start_time)
        self.refused(victim, self.ps_moved_by(2, victim.pid))

    def test_without_proc_one_second_is_another_process(self):
        self.point_at(self.home / "none")
        victim = self.recorded_job()
        self.assertNotIn("linux:", (self.job / "pid.start").read_text())
        self.refused(victim, self.ps_moved_by(1, victim.pid))

    def test_unreadable_ticks_leave_the_worker_unidentified(self):
        victim = self.recorded_job()
        (self.proc / str(victim.pid) / "stat").unlink()
        result = self.jobs("cancel")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("no signal was sent", result.stderr)
        self.assertIn("start ticks in /proc cannot be read", result.stderr)
        self.assert_alive(victim)

    def test_the_record_keeps_the_text_of_ps_first(self):
        victim = self.victim()
        self.set_ticks(victim.pid, 4242)
        self.assertEqual(self.record(victim.pid), f"{start_time(victim.pid)} linux:{BOOT}:4242")


class DispatchedJobTests(LinuxCase):
    def test_a_dispatched_job_is_cancelled_after_the_clock_was_stepped(self):
        # The record comes from a real background dispatch, the cancel from a second command.
        env, violations = offline_env.isolated_environment(self.home / "isolated", os.environ["PATH"])
        self.addCleanup(lambda: self.assertFalse(violations.exists()))
        bins, step = self.home / "bin", self.home / "step"
        bins.mkdir()
        # A ps that also keeps the stand-in /proc, and is one second later once `step` exists.
        (bins / "ps").write_text(textwrap.dedent(f"""\
            #!/bin/bash
            if [[ "$1 $2 $3" == "-o lstart= -p" ]]; then
              text="$(/bin/ps "$@")" || exit 1
              mkdir -p "{self.proc}/$4"
              echo "$4 (a b) S 1 $(printf '0 %.0s' {{1..17}})$(($4 + 7)) 0" > "{self.proc}/$4/stat"
              [[ ! -e "{step}" ]] || text="$(perl -MTime::Piece -MTime::Seconds -e '
                $_ = shift; s/^\\s+|\\s+$//g; s/ +/ /g;
                print +(Time::Piece->strptime($_, "%a %b %d %H:%M:%S %Y") + 1)->strftime("%a %b %e %H:%M:%S %Y")' "$text")"
              printf '%s\\n' "$text"
              exit 0
            fi
            exec /bin/ps "$@"
        """))
        gate = bins / "gate"
        gate.write_text("#!/bin/bash\nexec sleep 60\n")
        for tool in (bins / "ps", gate):
            tool.chmod(0o755)
        (self.home / "routing.local.yaml").write_text(f'fixture: exec "{gate}" -\n')
        env.update(OMNILANE_HOME=str(self.home), PATH=f"{bins}:{env['PATH']}")

        def omnilane(*args):
            return subprocess.run(["/bin/bash", str(self.repo / "bin/omnilane"), *args], env=env, text=True,
                                  capture_output=True, timeout=60, stdin=subprocess.DEVNULL)
        sent = omnilane("dispatch", "--background", "--workdir", str(self.home), "fixture", "offline check")
        self.assertEqual(sent.returncode, 0, sent.stderr)
        job = self.home / "jobs" / sent.stdout.split()[-1]
        end = time.monotonic() + 15
        while not (job / "pid").exists():
            self.assertLess(time.monotonic(), end, sent.stderr)
            time.sleep(0.05)
        pid = int((job / "pid").read_text())
        record = (job / "pid.start").read_text()
        step.touch()
        status = omnilane("jobs", "status", job.name)
        self.assertIn("running", status.stdout, status.stderr)
        cancelled = omnilane("jobs", "cancel", job.name)
        self.assertEqual(cancelled.returncode, 0, cancelled.stderr)
        self.assertIn("cancelled (exit", cancelled.stdout)
        with self.assertRaises(ProcessLookupError):
            os.kill(pid, 0)
        self.assertTrue(record.endswith(f" linux:{BOOT}:{pid + 7}\n"), record)


class CloseTests(LinuxCase):
    def close_late(self, victim, start, env=None):
        return self.fake_close(self.late_holder(victim.pid, start), env=env)

    def test_the_holder_is_signalled_when_ps_shows_another_second(self):
        victim = self.recorded_job("inbox.holder.pid")
        self.fake_close([], env=self.ps_moved_by(1, victim.pid))
        self.assert_killed_by(victim, signal.SIGUSR1)

    def late_and_one_second_off(self, start):
        victim = self.victim()
        self.set_ticks(victim.pid, 4242)
        return victim, self.close_late(victim, start(victim.pid), self.ps_moved_by(1, victim.pid))

    def test_a_late_holder_is_signalled_when_ps_shows_another_second(self):
        victim, _ = self.late_and_one_second_off(self.record)
        self.assert_killed_by(victim, signal.SIGUSR1)

    def not_proof(self, victim, result):
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("one second away from the recorded one", result.stderr)
        self.assertIn(f"kill -USR1 {victim.pid}", result.stderr)
        self.assert_alive(victim)

    def test_a_holder_of_an_older_version_one_second_off_is_not_signalled(self):
        victim = self.recorded_job("inbox.holder.pid", start=start_time)
        self.not_proof(victim, self.fake_close([], env=self.ps_moved_by(1, victim.pid)))

    def test_a_late_holder_of_an_older_version_one_second_off_is_not_signalled(self):
        self.not_proof(*self.late_and_one_second_off(start_time))

    def test_a_late_holder_with_unreadable_ticks_is_not_signalled(self):
        victim = self.victim()
        self.set_ticks(victim.pid, 4242)
        start = self.record(victim.pid)
        (self.proc / str(victim.pid) / "stat").unlink()
        result = self.close_late(victim, start)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("start ticks in /proc cannot be read", result.stderr)
        self.assert_alive(victim)

    def test_a_late_reused_pid_is_not_signalled(self):
        victim = self.victim()
        self.set_ticks(victim.pid, 4242)
        start = self.record(victim.pid)
        self.set_ticks(victim.pid, 4243)
        result = self.close_late(victim, start)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assert_alive(victim)

    def test_a_late_holder_of_an_older_version_two_seconds_off_is_not_signalled(self):
        victim = self.victim()
        self.set_ticks(victim.pid, 4242)
        self.close_late(victim, start_time(victim.pid), self.ps_moved_by(2, victim.pid))
        self.assert_alive(victim)


class SessionTests(LinuxCase):
    def entry(self, pid):
        # Sessions are recorded in the zone of the caller; the tests use UTC.
        path = self.home / "sessions" / f"{pid}.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"pid": pid, "session_id": "s", "start_time": self.record(pid)}))
        return path

    def test_an_entry_survives_another_second_and_is_pruned_for_a_reused_pid(self):
        victim = self.victim()
        self.set_ticks(victim.pid, 4242)
        path = self.entry(victim.pid)
        moved_env = dict(self.ps_moved_by(1, victim.pid), TZ="UTC")
        self.common("prune_stale_session_entries", env=moved_env)
        self.assertTrue(path.exists(), "the session of a running process was removed")
        self.set_ticks(victim.pid, 4243)
        self.common("prune_stale_session_entries", env=moved_env)
        self.assertFalse(path.exists())

    def test_an_entry_of_an_older_version_one_second_off_is_kept(self):
        victim = self.victim()
        self.set_ticks(victim.pid, 4242)
        path = self.entry(victim.pid)
        path.write_text(json.dumps({"pid": victim.pid, "session_id": "s", "start_time": start_time(victim.pid)}))
        for seconds, kept in ((0, True), (1, True), (2, False)):
            with self.subTest(seconds=seconds):
                self.common("prune_stale_session_entries", env=dict(self.ps_moved_by(seconds, victim.pid), TZ="UTC"))
                self.assertEqual(path.exists(), kept)


class CodexLiveTests(unittest.TestCase):
    A, B = "Tue Dec 22 11:56:09 2026", "Tue Dec 22 11:56:10 2026"

    def test_ticks_decide_where_both_sides_have_them(self):
        same = live.CodexLiveClient.same_identity
        self.assertTrue(same(f"{self.A} ticks:7", f"{self.B} ticks:7"))
        self.assertFalse(same(f"{self.A} ticks:7", f"{self.A} ticks:8"))
        self.assertFalse(same(f"{self.A} ticks:7", self.A))  # The ticks can no longer be read.
        self.assertTrue(same(self.A, f"{self.A} ticks:7"))
        self.assertFalse(same(self.A, f"{self.B} ticks:7"))
        self.assertFalse(same(self.A, self.B))
        self.assertFalse(same(self.A, None))

    def test_the_snapshot_and_the_later_reading_agree_when_the_clock_was_stepped(self):
        class Fake(live.CodexLiveClient):
            pass
        with patch.object(live.pathlib.Path, "read_bytes", lambda path: stat_line(20, 7, parent=10).encode()), \
                patch.object(live.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = f"10 1 {self.A}\n20 10 {self.A}\n"
            tracked = Fake.snapshot_descendants(10)
            run.return_value.stdout = f"S    {self.B}\n"
            self.assertEqual(tracked, {20: f"{self.A} ticks:7"})
            self.assertTrue(Fake.same_identity(tracked[20], Fake.process_identity(20)))

    def test_ticks_of_a_process_with_another_parent_are_not_recorded(self):
        with patch.object(live.pathlib.Path, "read_bytes", lambda path: stat_line(20, 7, parent=99).encode()), \
                patch.object(live.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = f"10 1 {self.A}\n20 10 {self.A}\n"
            self.assertEqual(live.CodexLiveClient.snapshot_descendants(10), {20: self.A})


class CallerIdentityTests(unittest.TestCase):
    def test_one_second_is_the_same_claude_process_only_on_linux(self):
        at = datetime.datetime(2026, 12, 22, 11, 56, 9, tzinfo=datetime.timezone.utc)
        second = datetime.timedelta(seconds=1)
        for platform, near in (("linux", True), ("darwin", False)):
            with self.subTest(platform=platform), patch.object(caller_identity.sys, "platform", platform):
                self.assertTrue(caller_identity._same_claude_start(at, at))
                self.assertEqual(caller_identity._same_claude_start(at, at + second), near)
                self.assertEqual(caller_identity._same_claude_start(at + second, at), near)
                self.assertFalse(caller_identity._same_claude_start(at, at + 2 * second))


if __name__ == "__main__":
    unittest.main()
