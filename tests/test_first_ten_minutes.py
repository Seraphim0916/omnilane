#!/usr/bin/env python3
"""What a new user meets first: missing tools, a second CLI, an incomplete package."""
import offline_env  # Activate suite isolation for direct file execution.
import contextlib
import fnmatch
import io
import json
import os
import pty
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import test_resign_init as init_fixtures

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/lib"))
import overlay_diagnostics
import resign_init

resign = init_fixtures.resign


class FreshHost(unittest.TestCase):
    """An empty home and only the allowlisted utilities; no vendor CLI at all."""
    def setUp(self):
        base = tempfile.TemporaryDirectory()
        self.addCleanup(base.cleanup)
        self.root = Path(base.name)
        self.env, _ = offline_env.isolated_environment(self.root / "host", os.environ["PATH"])
        self.tools = self.root / "host/utilities"
        self.home = Path(self.env["HOME"]) / ".omnilane"

    def omnilane(self, *args, repo=ROOT):
        return subprocess.run(["/bin/bash", str(repo / "bin/omnilane"), *args], env=self.env, cwd=self.root,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    def add_cli(self, name, body="exit 0"):
        path = self.tools / name
        path.write_text(f"#!/bin/sh\n{body}\n")
        path.chmod(0o755)

    def without(self, *names):
        for name in names:
            (self.tools / name).unlink()


class MissingToolTests(FreshHost):
    def failures(self):
        result = self.omnilane("doctor", "--json")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        return [c["message"] for c in json.loads(result.stdout)["checks"] if c["level"] == "FAIL" and c["check"] == "prerequisites"]

    def test_doctor_fails_without_python(self):
        self.without("python", "python3")
        self.assertIn("python3 is not installed", self.failures()[0])

    def test_doctor_fails_when_python_is_only_a_placeholder(self):
        self.without("python", "python3")
        self.add_cli("python3", "exit 1")
        self.assertIn("xcode-select --install", self.failures()[0])

    def test_doctor_and_dispatch_name_the_package_when_ps_is_missing(self):
        self.without("ps")
        self.add_cli("claude")
        self.assertIn("procps", self.failures()[0])
        result = self.omnilane("route", "--operator-asserted-human", "--mode", "advise",
                               "--workdir", str(self.root), "triage", "fixture")
        self.assertEqual(result.returncode, 1)
        self.assertIn("procps", result.stderr)
        self.assertNotIn("sandbox", result.stderr)

    def test_a_perl_without_its_modules_is_reported(self):
        self.without("perl")
        self.add_cli("perl", "exit 2")
        self.assertIn("apt-get install perl", self.failures()[0])
        with patch.dict(os.environ, PATH=str(self.tools)):
            self.assertEqual(resign_init.missing_tools(), ["the full Perl (package perl)"])

    def test_doctor_names_the_agy_command(self):
        result = self.omnilane("doctor")
        self.assertIn("gemini(agy)", result.stdout)

    def test_refusal_says_that_no_cli_is_installed(self):
        result = self.omnilane("route", "--dry-run", "--operator-asserted-human", "triage", "fixture")
        self.assertEqual(result.returncode, 4)
        human = result.stderr.splitlines()[0]
        self.assertIn("none of the CLIs this lane can use is installed (codex, claude, agy)", human)
        self.assertNotIn("first-time setup", human)
        self.assertNotIn("resign", human)

    def test_refusal_keeps_the_setup_advice_when_a_lane_cli_is_installed(self):
        self.add_cli("agy")
        result = self.omnilane("route", "--dry-run", "--operator-asserted-human", "triage", "fixture")
        self.assertEqual(result.returncode, 4)
        self.assertIn("Next: omnilane resign --init", result.stderr.splitlines()[0])

    def test_vendor_agy_is_explained(self):
        result = self.omnilane("resign", "--check", "--vendor", "agy")
        self.assertEqual(result.returncode, 2)
        self.assertIn("use --vendor gemini", result.stderr)


class OneCauseTests(FreshHost):
    """Whatever he types first, an unusable Python is named once, as doctor names it."""
    COMMANDS = (("whoami",), ("resign", "--check"), ("subscription", "detect"),
                ("route", "--dry-run", "--operator-asserted-human", "triage", "fixture"))

    def check(self, cause):
        self.add_cli("claude")
        doctor = self.omnilane("doctor")
        self.assertEqual(doctor.returncode, 1)
        self.assertNotIn("xcrun", doctor.stdout + doctor.stderr)
        line = next(l for l in doctor.stdout.splitlines() if l.startswith("FAIL  prerequisites"))
        message = line.split("prerequisites", 1)[1].strip()
        self.assertIn(cause, message)
        self.assertIn("xcode-select --install", message)
        for command in self.COMMANDS:
            with self.subTest(command=command):
                result = self.omnilane(*command)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stderr.splitlines(), [f"omnilane: {message}. Then run this again."])
                self.assertEqual(result.stdout, "")

    def python(self, body):
        self.without("python", "python3")
        self.add_cli("python3", body)

    def test_python_that_does_not_start(self):
        self.python("echo 'xcrun: error: invalid active developer path' >&2; exit 1")
        self.check("python3 does not start")

    def test_python_that_is_too_old(self):
        self.python('case "$2" in "") exit 0 ;; *) exit 1 ;; esac')
        self.check("python3 is older than 3.9")

    def test_no_python(self):
        self.without("python", "python3")
        self.check("python3 is not installed")


class NoCliTests(FreshHost):
    def test_doctor_fails_with_the_next_step(self):
        result = self.omnilane("doctor")
        self.assertEqual(result.returncode, 1, result.stdout)
        failed = [l for l in result.stdout.splitlines() if l.startswith("FAIL")]
        self.assertEqual(len(failed), 1, result.stdout)
        self.assertIn("Install and sign in to at least one: claude, codex, grok or agy", failed[0])
        self.add_cli("codex")
        self.assertEqual(self.omnilane("doctor").returncode, 0)


class PinnedOverlayTests(FreshHost):
    """`resign --init` writes a plain export to local.sh; a later smoke must survive it."""
    def overlay(self, **extra):
        self.home.mkdir(exist_ok=True)
        (self.home / "local.sh").write_text("export OMNILANE_AA_TRANSPORT_OVERLAY=/live.json\n")
        return subprocess.run(["/bin/bash", "-euc", 'source "$1"; printf %s "$OMNILANE_AA_TRANSPORT_OVERLAY"',
                               "fixture", str(ROOT / "scripts/lib/common.sh")],
                              env=dict(self.env, **extra), capture_output=True, text=True, check=True).stdout

    def test_a_pinned_digest_keeps_the_overlay_it_belongs_to(self):
        self.assertEqual(self.overlay(OMNILANE_AA_TRANSPORT_OVERLAY="/staged.json",
                                      OMNILANE_AA_OVERLAY_SHA256="0" * 64), "/staged.json")

    def test_local_sh_still_decides_without_a_digest(self):
        self.assertEqual(self.overlay(OMNILANE_AA_TRANSPORT_OVERLAY="/other.json"), "/live.json")
        self.assertEqual(self.overlay(), "/live.json")


class SecondCliTests(FreshHost):
    """The whole path with offline stand-in programs, including the background smoke job."""
    def resign(self, *args):
        master, terminal = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, terminal)
        result = subprocess.run(["/bin/bash", str(ROOT / "bin/omnilane"), "resign", *args], env=self.env,
                                cwd=self.root, stdin=terminal, capture_output=True, text=True, timeout=300)
        return result.returncode, result.stdout + result.stderr

    def stand_in(self, name):
        shutil.copy(ROOT / f"tests/fixtures/stand_in_{name}.py", self.tools / name)
        (self.tools / name).chmod(0o755)

    def test_a_cli_can_be_added_after_the_first_setup(self):
        self.stand_in("claude")
        code, output = self.resign("--init", "--vendor", "claude")
        self.assertEqual(code, 0, output)
        self.assertIn("export OMNILANE_AA_TRANSPORT_OVERLAY=", (self.home / "local.sh").read_text())
        self.stand_in("codex")
        self.resign("--vendor", "codex")
        code, output = self.resign("--approve", "codex", "--vendor", "codex")
        logs = "".join(p.read_text(errors="replace") for p in self.home.glob("jobs/*/worker.log"))
        self.assertNotIn("transport overlay changed", logs)
        self.assertEqual(code, 0, output)
        self.assertRegex(output, r"ready to dispatch: claude \(\d+ rows\), codex \(\d+ rows\)")


class InstallerTests(FreshHost):
    def install(self):
        return subprocess.run(["/bin/bash", str(ROOT / "install.sh")], cwd=self.root, stdin=subprocess.DEVNULL,
                              env=dict(self.env, OMNILANE_HOOKS="none", OMNILANE_LANG="en"),
                              capture_output=True, text=True, timeout=60)

    def test_without_a_cli_it_says_what_to_do_next(self):
        result = self.install()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Install one of them, sign in, then run ./install.sh again", result.stdout + result.stderr)

    def test_it_prints_the_path_line_and_the_missing_tools(self):
        self.add_cli("codex")
        self.without("ps")
        result = self.install()
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, output)
        self.assertIn('export PATH="$HOME/.local/bin:$PATH"', output)
        self.assertIn("Missing required tools; install them before dispatching: ps", output)
        self.env["PATH"] = f"{self.env['HOME']}/.local/bin:{self.env['PATH']}"
        self.assertNotIn("export PATH=", self.install().stdout)


class InitTests(init_fixtures.InitTests):
    # Reuse the fixture, not its tests.
    def test_missing_tools_stop_before_any_request(self):
        with patch.object(resign_init, "missing_tools", return_value=["fixture tool"]):
            self.assertEqual(self.run_init("--vendor", "codex"), resign.EXIT_HOST_CONFIG)
        self.assertEqual(self.probed, [])
        self.assertIn("no request was sent", self.output.getvalue() + self.errors.getvalue())

    def test_second_init_names_the_command_that_adds_the_cli(self):
        self.live.write_text("{}")
        self.assertEqual(self.run_init("--vendor", "codex"), resign.EXIT_UNCONFIGURED)
        self.assertIn("Next: omnilane resign --vendor codex", self.output.getvalue() + self.errors.getvalue())

    def test_a_failed_sweep_says_why(self):
        def broken(vendor, root, **kwargs):
            return dict(outcome="failed", passed=[], failed=[], detail="fixture cause")
        self.run_init("--vendor", "codex", sweep=broken)
        self.assertIn("codex: fixture cause", self.output.getvalue() + self.errors.getvalue())


for name in dir(init_fixtures.InitTests):
    if name.startswith("test_"):
        setattr(InitTests, name, None)


class SetupGroupTests(unittest.TestCase):
    def rows(self, vendor, reason="not probed on this host"):
        return [dict(vendor=vendor, config_id=f"{vendor}/{n}", reason=reason) for n in range(3)]

    def groups(self, rows, verified=(), installed=()):
        with patch.object(overlay_diagnostics.shutil, "which", side_effect=lambda n: n if n in installed else None), \
                patch("build_overlay.cli_command", side_effect=lambda n: n):
            return overlay_diagnostics.setup_groups(rows, set(verified))

    def test_absent_cli_is_one_pass_line(self):
        kept, lines = self.groups(self.rows("codex"))
        self.assertEqual((kept, len(lines), lines[0][0]), ([], 1, "PASS"))
        self.assertEqual(len(lines[0][2]["config_ids"]), 3)

    def test_installed_cli_is_one_warning_with_a_command(self):
        _, lines = self.groups(self.rows("gemini"), installed=("agy",))
        self.assertEqual((len(lines), lines[0][0]), (1, "WARN"))
        self.assertIn("omnilane resign --vendor gemini", lines[0][1])

    def test_failures_and_partly_verified_vendors_keep_every_row(self):
        rows = self.rows("grok", "api-error") + self.rows("claude")
        self.assertEqual(self.groups(rows, verified=("claude",)), (rows, []))


class PackageTests(FreshHost):
    """Run the files npm ships, not the checkout."""
    def test_packed_files_are_enough_for_the_offline_commands(self):
        entries = json.loads((ROOT / "package.json").read_text())["files"]
        packed = self.root / "package"
        excluded = [e[1:] for e in entries if e.startswith("!")]
        for entry in (e for e in entries if not e.startswith("!")):
            source = ROOT / entry
            self.assertTrue(source.exists(), f"package.json lists a missing file: {entry}")
            for path in ([source] if source.is_file() else source.rglob("*")):
                relative = path.relative_to(ROOT)
                if path.is_file() and not any(fnmatch.fnmatch(str(relative), "*" + e.lstrip("*")) for e in excluded):
                    (packed / relative).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, packed / relative)
        for command in (("subscription", "detect"), ("native-context", "--install"), ("doctor",), ("list",)):
            with self.subTest(command=command):
                result = self.omnilane(*command, repo=packed)
                self.assertNotIn("Traceback", result.stderr)
                self.assertNotIn("No such file", result.stderr)


class WhoamiTests(FreshHost):
    def test_a_person_is_not_told_to_repeat_whoami_with_a_flag(self):
        import caller_identity
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors), patch.object(
                caller_identity, "read_caller",
                side_effect=ValueError("no vendor CLI among this process's ancestors; fixture")):
            self.assertEqual(caller_identity.main([]), 3)
        self.assertIn("whoami is for AI assistants", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
