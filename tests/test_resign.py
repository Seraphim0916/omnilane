#!/usr/bin/env python3
"""Offline tests for the signer check, the probe plan and the re-sign flow.

Nothing here runs a vendor CLI: codesign, launchctl, the probe and the smoke
dispatch are all replaced, and every file lives under the suite's default temporary directory.
"""
from __future__ import annotations

import offline_env  # Activate suite isolation for direct file execution.
import copy
import fcntl
import hashlib
import json
import os
import socket
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/lib"))
import aa_policy  # noqa: E402
import build_overlay  # noqa: E402
import cli_provenance  # noqa: E402
import probe_sweep  # noqa: E402
import resign  # noqa: E402



def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def codesign(described: str, verify_rc: int = 0):
    def runner(argv, **_):
        if "--verify" in argv:
            return SimpleNamespace(returncode=verify_rc, stdout="", stderr="")
        return SimpleNamespace(returncode=0, stdout="", stderr=described)
    return runner


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.target = Path(self.tmp.name).resolve() / "sample"
        self.target.write_bytes(b"\xcf\xfa\xed\xfe" + b"fake Mach-O")
        platform = patch.object(sys, "platform", "darwin")
        platform.start()
        self.addCleanup(platform.stop)
    TEAM = "Identifier=codex\nAuthority=Developer ID Application: X (TEAM123456)\nTeamIdentifier=TEAM123456\n"
    ADHOC = "Identifier=2.1.276.patchtmp\nSignature=adhoc\nTeamIdentifier=not set\n"

    def test_reads_the_signing_team(self):
        self.assertEqual(cli_provenance.facts(self.target, codesign(self.TEAM)),
                         {"kind": "developer-id", "signer": "TEAM123456", "identifier": "codex", "valid": True})

    def test_adhoc_and_invalid_signatures_are_not_a_team(self):
        self.assertEqual(cli_provenance.facts(self.target, codesign(self.ADHOC))["signer"], "adhoc")
        self.assertEqual(cli_provenance.facts(self.target, codesign(self.TEAM, 1))["signer"], "unsigned")

    def test_a_trusted_adhoc_update_passes_only_in_its_install_location(self):
        adhoc = {"signer": "adhoc", "identifier": "x", "valid": True}
        trusted = {**adhoc, "operator_trust": cli_provenance.TRUST_ADHOC}
        old = "/u/.local/share/claude/versions/2.1.276"
        self.assertTrue(cli_provenance.verdict(trusted, old, adhoc, "/u/.local/share/claude/versions/2.1.278")[0])
        allowed, reason = cli_provenance.verdict(trusted, old, adhoc, "/tmp/elsewhere/2.1.278")
        self.assertFalse(allowed); self.assertIn("outside the location", reason)
        allowed, reason = cli_provenance.verdict(adhoc, old, adhoc, "/u/.local/share/claude/versions/2.1.278")
        self.assertFalse(allowed); self.assertIn("--trust-adhoc", reason)
        unsigned = {"signer": "unsigned", "identifier": None, "valid": False}
        self.assertFalse(cli_provenance.verdict(trusted, old, unsigned, "/u/.local/share/claude/versions/2.1.278")[0])

    def test_a_version_bump_stays_in_the_family_and_a_new_directory_does_not(self):
        old = "/Users/u/.grok/downloads/grok-1.0.25-macos-aarch64"
        self.assertEqual(cli_provenance.family(old),
                         cli_provenance.family("/Users/u/.grok/downloads/grok-1.0.30-macos-aarch64"))
        self.assertNotEqual(cli_provenance.family(old),
                            cli_provenance.family("/tmp/grok-1.0.30-macos-aarch64"))

    def test_the_verdict(self):
        team = {"signer": "TEAM123456"}
        path = "/opt/.codex/packages/standalone/releases/1.2.3/bin/codex"
        cases = [
            (team, path, team, "/opt/.codex/packages/standalone/releases/1.3.0/bin/codex", True),
            (team, path, {"signer": "OTHERTEAM1"}, "/opt/.codex/packages/standalone/releases/1.3.0/bin/codex", False),
            (team, path, team, "/tmp/.codex/packages/standalone/releases/1.3.0/bin/codex", False),
            (team, path, {"signer": "adhoc"}, path, False),
            ({"signer": "adhoc"}, path, {"signer": "adhoc"}, path, False),
            (None, path, team, path, False),
        ]
        for recorded, recorded_path, current, current_path, expected in cases:
            with self.subTest(current=current, path=current_path, recorded=recorded):
                allowed, reason = cli_provenance.verdict(recorded, recorded_path, current, current_path)
                self.assertIs(allowed, expected, reason)
                self.assertTrue(reason)


class ProbePlanTests(unittest.TestCase):
    def test_every_proven_row_has_exactly_one_planned_probe(self):
        planned = {entry["name"] for vendor in probe_sweep.VENDORS for entry in probe_sweep.plan(vendor)}
        self.assertEqual(planned, {evidence for _, _, evidence in build_overlay.PROVEN.values()})

    def test_commands_carry_the_selector_under_test(self):
        self.assertIn('model_reasoning_effort="none"',
                      probe_sweep.command("codex", "gpt-5.6-sol", None))
        self.assertNotIn("--effort", probe_sweep.command("claude", "claude-haiku-4-5", None))
        self.assertEqual(probe_sweep.command("gemini", "gemini-3.8-flash-low", None, "../app")[1],
                         "--app_data_dir=../app")
        grok = probe_sweep.command("grok", "grok-4.6", "xhigh")
        self.assertEqual(grok[grok.index("--reasoning-effort") + 1], "xhigh")


class SweepTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / "sweep"

    def prober(self, verdicts):
        calls = []

        def run(name, argv, *, root, vendor, expected_token, app_root=None):
            calls.append(name)
            evidence = root / "evidence"
            evidence.mkdir(parents=True, exist_ok=True)
            verdict, reason, err = verdicts(name, calls.count(name))
            (evidence / f"{name}.stderr").write_text(err)
            (evidence / f"{name}.stdout").write_text("")
            record = {"verdict": verdict, "verdict_reason": reason, "evidence_tier": "billed-model",
                      "stdout": str(evidence / f"{name}.stdout"),
                      "stderr": str(evidence / f"{name}.stderr")}
            (evidence / f"{name}.json").write_text(json.dumps(record))
            return record
        return run, calls

    def test_a_background_session_is_unprobeable_for_keychain_vendors(self):
        run, calls = self.prober(lambda *_: ("pass", "", ""))
        with patch.object(sys, "platform", "darwin"):
            report = probe_sweep.sweep("grok", self.root, run_probe=run,
                                       manager=lambda: "Background", log=lambda _: None)
        self.assertEqual(report["outcome"], "unprobeable")
        self.assertIn("keychain", report["detail"])
        self.assertEqual(calls, [])

    def test_codex_is_probed_from_any_session(self):
        run, calls = self.prober(lambda *_: ("pass", "", ""))
        report = probe_sweep.sweep("codex", self.root, run_probe=run,
                                   manager=lambda: "Background", log=lambda _: None)
        self.assertEqual(report["outcome"], "done")
        self.assertEqual(len(calls), len(probe_sweep.plan("codex")))

    def test_an_expired_login_is_not_logged_in(self):
        # claude 2.1.278 after an update: every probe fails with this, and waiting will not fix it.
        for text in ("Failed to authenticate: OAuth session expired and could not be refreshed",
                     "Error: Invalid API key", "HTTP 401 Unauthorized"):
            with self.subTest(text=text):
                run, calls = self.prober(lambda *_, t=text: ("fail", "result-error: " + t, ""))
                report = probe_sweep.sweep("claude", self.root, run_probe=run,
                                           manager=lambda: "Aqua", log=lambda _: None)
                self.assertEqual(report["outcome"], "unprobeable")
                self.assertIn("log in", report["detail"])
                self.assertEqual(len(calls), 1)

    def test_not_logged_in_aborts_and_leaves_no_descriptor(self):
        run, calls = self.prober(lambda *_: ("fail", "exit-code: 1", "Error: Not signed in.\n"))
        report = probe_sweep.sweep("grok", self.root, run_probe=run,
                                   manager=lambda: "Aqua", log=lambda _: None)
        self.assertEqual(report["outcome"], "unprobeable")
        self.assertEqual(len(calls), 1)
        self.assertEqual(list((self.root / "evidence").glob("gk-*.json")), [])

    def test_a_transient_failure_is_retried_once(self):
        def verdicts(name, attempt):
            if name == "gk-grok-4_7-high" and attempt == 1:
                return "fail", "API error (status 403 Forbidden): permission-denied", ""
            return "pass", "", ""
        run, calls = self.prober(verdicts)
        report = probe_sweep.sweep("grok", self.root, run_probe=run,
                                   manager=lambda: "Aqua", log=lambda _: None)
        self.assertEqual(report["outcome"], "done")
        self.assertEqual(report["failed"], [])
        self.assertEqual(calls.count("gk-grok-4_7-high"), 2)

    def test_a_real_selector_failure_is_recorded_not_retried(self):
        def verdicts(name, _attempt):
            if "5_6-terra" in name:
                return "fail", "upstream 400: model is not supported", ""
            return "pass", "", ""
        refused = [entry["name"] for entry in probe_sweep.plan("codex") if "5_6-terra" in entry["name"]]
        self.assertIn("cx-gpt-5_6-terra-max", refused)
        run, calls = self.prober(verdicts)
        report = probe_sweep.sweep("codex", self.root, run_probe=run,
                                   manager=lambda: "Aqua", log=lambda _: None)
        self.assertEqual(report["outcome"], "done")
        self.assertEqual(len(report["failed"]), len(refused))
        self.assertEqual(calls.count("cx-gpt-5_6-terra-max"), 1)
        self.assertTrue((self.root / "evidence/cx-gpt-5_6-terra-max.json").exists())

    def test_only_missing_probes_just_the_rows_without_evidence(self):
        names = [entry["name"] for entry in probe_sweep.plan("grok")]
        evidence = self.root / "evidence"
        evidence.mkdir(parents=True)
        for name in names[1:]:
            (evidence / f"{name}.json").write_text("{}")
        run, calls = self.prober(lambda *_: ("fail", "upstream 400: model is not supported", ""))
        report = probe_sweep.sweep("grok", self.root, run_probe=run, manager=lambda: "Aqua",
                                   log=lambda _: None, only_missing=True)
        self.assertEqual(calls, names[:1])
        # The rows left alone still hold, so one new row failing does not fail the vendor.
        self.assertEqual((report["outcome"], len(report["failed"])), ("done", 1))

    def test_only_missing_with_full_evidence_needs_no_session(self):
        evidence = self.root / "evidence"
        evidence.mkdir(parents=True)
        for entry in probe_sweep.plan("grok"):
            (evidence / f"{entry['name']}.json").write_text("{}")
        run, calls = self.prober(lambda *_: ("pass", "", ""))
        with patch.object(sys, "platform", "darwin"):
            report = probe_sweep.sweep("grok", self.root, run_probe=run, manager=lambda: "Background",
                                       log=lambda _: None, only_missing=True)
        self.assertEqual((report["outcome"], calls), ("done", []))


def fixture_install_path(base, vendor, version):
    """Use real vendor layouts so location-policy tests do not invent families."""
    suffixes = {
        "claude": f".local/share/claude/versions/{version}",
        "codex": f".codex/packages/standalone/releases/{version}/bin/codex",
        "grok": f".grok/downloads/grok-{version}-macos-aarch64",
        "gemini": "opt/gemini/agy",
    }
    return base / suffixes[vendor]


class ResignTests(unittest.TestCase):
    """A host with four fake CLIs, a signed overlay, and then an update."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.home = self.base / "home"
        self.bins = {}
        for vendor in resign.VENDORS:
            path = fixture_install_path(self.base, vendor, "1.0.0")
            path.parent.mkdir(parents=True)
            path.write_text(f"{vendor} 1.0.0\n")
            self.bins[vendor] = path
        self.signers = {vendor: f"TEST{index:06d}" for index, vendor in enumerate(resign.VENDORS)}
        self.sweep_root = self.home / "transport-evidence" / "first"
        (self.sweep_root / "evidence").mkdir(parents=True)
        for vendor in resign.VENDORS:
            for entry in probe_sweep.plan(vendor):
                self.descriptor(self.sweep_root, entry["name"], "pass")
        self.live = self.home / "transport-contracts.local.json"
        env = patch.dict(os.environ, {"OMNILANE_HOME": str(self.home),
                                      "OMNILANE_AA_TRANSPORT_OVERLAY": str(self.live)})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("OMNILANE_AA_OVERLAY_SHA256", None)
        for target, replacement in (
                (build_overlay, {"cli_path": lambda name: self.bins[self.vendor_of(name)]}),
                (cli_provenance, {"facts": self.facts})):
            for attribute, value in replacement.items():
                patcher = patch.object(target, attribute, value)
                patcher.start()
                self.addCleanup(patcher.stop)
        which = patch.object(resign.shutil, "which",
                             lambda name: str(self.bins[self.vendor_of(name)]))
        which.start()
        self.addCleanup(which.stop)
        self.sweeps = []
        # Tests written for whole-vendor re-probing after an update now drive
        # that path through `resign --full`; tests of the default carry set this.
        self.carry_updates = False
        self.updated = set()
        self.only_missing = {}
        self.probed = {}
        self.build(self.sweep_root)
        self.live.write_bytes((self.sweep_root / "transport-contracts.local.json").read_bytes())

    def vendor_of(self, cli_name):
        if cli_name.startswith("grok-"):
            return "grok"
        if len(cli_name.split(".")) >= 2 and all(part.isdigit() for part in cli_name.split(".")):
            return "claude"
        return next(v for v, name in build_overlay.CLI_NAMES.items() if name == cli_name)

    def facts(self, path, runner=None):
        vendor = self.vendor_of(Path(path).name)
        signer = self.signers[vendor]
        kind = signer if signer in ("adhoc", "unsigned", "invalid", "unverifiable", "script", "no-platform-signature") else "developer-id"
        return {"kind": kind, "signer": signer, "identifier": vendor,
                "valid": kind in ("adhoc", "developer-id")}

    def descriptor(self, root, name, verdict):
        from probe_fixture import write_probe
        vendor, entry = next((vendor, entry) for vendor in probe_sweep.VENDORS
                             for entry in probe_sweep.plan(vendor) if entry["name"] == name)
        write_probe(root / "evidence", vendor, entry, verdict)

    def build(self, root):
        with patch("builtins.print"):
            build_overlay.main(["--root", str(root), "--source", "test"])

    def update(self, vendor, version="1.1.0", directory=None):
        path = (Path(directory) / build_overlay.CLI_NAMES[vendor] if directory
                else fixture_install_path(self.base, vendor, version))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{vendor} {version}\n")
        self.bins[vendor] = path
        self.updated.add(vendor)
        return path

    def run_resign(self, *, outcome="done", outcomes=None, smoke=(True, "ok"), failing=(), canary=(True, "v"), _argv=None, **flags):
        def sweep(vendor, root, log=print, only_missing=False, **_):
            self.sweeps.append(vendor)
            self.only_missing[vendor] = only_missing
            entries = probe_sweep.plan(vendor)
            if only_missing:
                entries = [e for e in entries if not (root / "evidence" / f"{e['name']}.json").is_file()]
            vendor_outcome = (outcomes or {}).get(vendor, outcome)
            if vendor_outcome != "done":
                return {"vendor": vendor, "outcome": vendor_outcome, "detail": "stub",
                        "passed": [], "failed": []}
            self.probed[vendor] = [e["config_id"] for e in entries]
            if outcome == "done":
                for entry in entries:
                    self.descriptor(root, entry["name"],
                                    "fail" if entry["config_id"] in failing else "pass")
            return {"vendor": vendor, "outcome": outcome, "detail": "stub",
                    "passed": [e["config_id"] for e in entries if e["config_id"] not in failing],
                    "failed": [e["config_id"] for e in entries if e["config_id"] in failing]}
        args = Namespace(check=False, vendor=None, approve=None, trust_adhoc=None, no_smoke=False, json=False,
                         record_signers=False, allow_shrink=False)
        for key, value in flags.items():
            setattr(args, key, value)
        if not getattr(self, "carry_updates", True) and getattr(self, "updated", None) and "full" not in flags:
            args.full = sorted(self.updated)
        self.lines = []
        with patch.object(probe_sweep, "sweep", sweep), \
                patch.object(resign, "canary", lambda cli: canary), \
                patch.object(resign, "smoke", lambda *a, **k: smoke), \
                patch("builtins.print") as output:
            result = resign.main(_argv) if _argv is not None else resign.resign(args, log=self.lines.append)
            self.printed = [str(call.args[0]) for call in output.call_args_list if call.args]
            if result == resign.EXIT_OK and getattr(self, "updated", None) and not args.check:
                self.updated.clear()
            return result

    def missing_cli(self, vendor):
        return patch.object(resign.shutil, "which", lambda name:
                            None if self.vendor_of(name) == vendor
                            else str(self.bins[self.vendor_of(name)]))

    def hold_resign_lock(self):
        lock = os.open(self.live.with_name(self.live.name + ".resign.lock"), os.O_RDWR | os.O_CREAT, 0o600)
        self.addCleanup(os.close, lock)
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return lock

    def test_a_second_resign_is_refused_while_another_holds_the_lock(self):
        self.update("codex")
        before = self.live.read_bytes()
        lock = self.hold_resign_lock()
        self.assertEqual(self.run_resign(), resign.EXIT_BUSY)
        self.assertEqual(self.sweeps, [])
        self.assertEqual(self.live.read_bytes(), before)
        self.assertTrue(any("already running" in line for line in self.lines), self.lines)
        fcntl.flock(lock, fcntl.LOCK_UN)
        self.assertEqual(self.run_resign(), resign.EXIT_OK)
        self.assertEqual(self.sweeps, ["codex"])

    def test_check_reports_drift_while_another_resign_holds_the_lock(self):
        self.update("codex")
        self.hold_resign_lock()
        self.assertEqual(self.run_resign(check=True), resign.EXIT_DRIFT)

    def vendor_mappings(self, vendor):
        return [m for m in json.loads(self.live.read_text())["mappings"]
                if m["identity"]["vendor"] == vendor]

    def test_missing_cli_keeps_installed_mappings_when_another_vendor_proceeds(self):
        before = self.vendor_mappings("grok")
        evidence = [e for e in json.loads(self.live.read_text())["evidence"]
                    if e.get("vendor") == "grok"]
        self.update("codex")
        with self.missing_cli("grok"):
            self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR, self.lines)
        after = self.vendor_mappings("grok")
        self.assertEqual(len(after), len(before), "installed overlay lost grok mappings")
        self.assertEqual([{k: v for k, v in m.items() if k != "pending_recheck"}
                          for m in after], before)
        self.assertTrue(all(m["pending_recheck"]["consecutive_runs"] == 1 for m in after))
        self.assertEqual([e for e in json.loads(self.live.read_text())["evidence"]
                          if e.get("vendor") == "grok"], evidence)

    def test_only_missing_cli_advances_pending_without_rebuilding(self):
        before = self.vendor_mappings("grok")
        with self.missing_cli("grok"), patch.object(build_overlay, "main") as builder:
            self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR, self.lines)
            builder.assert_not_called()
        after = self.vendor_mappings("grok")
        self.assertEqual(len(after), len(before))
        self.assertTrue(all("pending_recheck" in m for m in after),
                        "held-only run leaves mappings unchanged with no pending counter")
        self.assertEqual(after[0]["pending_recheck"]["consecutive_runs"], 1)

    def assert_pending(self, vendor, reason, count, before):
        mappings = self.vendor_mappings(vendor)
        self.assertEqual([{k: v for k, v in m.items() if k != "pending_recheck"}
                          for m in mappings],
                         [{k: v for k, v in m.items() if k != "pending_recheck"}
                          for m in before])
        for mapping in mappings:
            mark = mapping["pending_recheck"]
            self.assertEqual((mark["reason"], mark["consecutive_runs"]), (reason, count))
            self.assertTrue(mark["at"])
        self.assertEqual(resign.verified(self.live)[vendor], len(before))

    def test_two_missing_cli_runs_remove_mappings_even_without_other_work(self):
        before = self.vendor_mappings("grok")
        with self.missing_cli("grok"), patch.object(build_overlay, "main") as builder:
            self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR)
            self.assert_pending("grok", "CLI not found", 1, before)
            self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR)
            builder.assert_not_called()
        self.assertEqual(self.vendor_mappings("grok"), [])
        self.assertFalse(any(e.get("vendor") == "grok"
                             for e in json.loads(self.live.read_text())["evidence"]))
        self.assertTrue(any("grok mappings removed after two consecutive runs" in l
                            for l in self.lines), self.lines)
        self.assertEqual(len(list(self.home.glob(self.live.name + ".before-*"))), 2)

    def test_two_missing_cli_runs_remove_mappings_alongside_successful_reprobes(self):
        with self.missing_cli("grok"):
            for count in (1, 2):
                new = self.update("codex", version=f"1.{count}.0")
                self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR, self.lines)
                self.assertEqual(self.pinned("codex"), str(new))
                mappings = self.vendor_mappings("grok")
                self.assertEqual(bool(mappings), count == 1)
        self.assertTrue(any("grok mappings removed after two consecutive runs" in l
                            for l in self.lines))

    def repeat_hold(self, reason, **flags):
        before = self.vendor_mappings("grok")
        evidence = [e for e in json.loads(self.live.read_text())["evidence"]
                    if e.get("vendor") == "grok"]
        for count in (1, 2, 3):
            self.assertEqual(self.run_resign(vendor=["grok"], **flags), resign.EXIT_OPERATOR)
            self.assert_pending("grok", reason, count, before)
            self.assertEqual([e for e in json.loads(self.live.read_text())["evidence"]
                              if e.get("vendor") == "grok"], evidence)

    def test_signer_holds_never_retire_mappings(self):
        self.update("grok")
        self.signers["grok"] = "TEST000010"
        self.repeat_hold("signer gate refused")

    def test_canary_holds_never_retire_mappings(self):
        self.update("grok")
        self.repeat_hold("canary failed", canary=(False, "version failed"))

    def test_unprobeable_holds_never_retire_mappings(self):
        self.update("grok")
        self.repeat_hold("sweep unfinished", outcome="unprobeable")

    def test_unfinished_holds_never_retire_mappings(self):
        self.update("grok")
        self.repeat_hold("sweep unfinished", outcome="partial")

    def test_regressed_holds_never_retire_mappings(self):
        self.update("grok")
        self.repeat_hold("regressed", failing=("grok/grok-4-7-high",))

    def test_a_held_vendor_keeps_the_failed_output_beside_the_restored_evidence(self):
        self.update("grok")
        failing = "grok/grok-4-7-high"
        name = next(e["name"] for e in probe_sweep.plan("grok") if e["config_id"] == failing)
        before = {p.name for p in (self.home / "transport-evidence").iterdir()}
        self.assertEqual(self.run_resign(vendor=["grok"], failing=(failing,)), resign.EXIT_OPERATOR)
        new_roots = [p for p in (self.home / "transport-evidence").iterdir() if p.name not in before]
        self.assertEqual(len(new_roots), 1, new_roots)
        evidence = new_roots[0] / "evidence"
        self.assertEqual(json.loads((evidence / f"{name}.json").read_text())["verdict"], "pass")
        self.assertEqual(json.loads((evidence / f"{name}.failed.json").read_text())["verdict"], "fail")
        self.assertEqual(sorted(p.name for p in evidence.glob("*.failed.*")),
                         sorted(f"{name}.failed.{suffix}" for suffix in ("json", "stdout")))
        self.assertTrue(any(f"kept this run's output for {failing}" in line for line in self.lines),
                        self.lines)

    def test_an_older_failed_output_in_the_restored_evidence_does_not_replace_this_runs(self):
        self.update("grok")
        failing = "grok/grok-4-7-high"
        name = next(e["name"] for e in probe_sweep.plan("grok") if e["config_id"] == failing)
        source = resign.previous_root(json.loads(self.live.read_text())) / "evidence"
        (source / f"{name}.failed.json").write_text(json.dumps({"verdict": "fail", "older_run": True}))
        (source / f"{name}.failed.stdout").write_text("older run's output\n")
        (source / f"{name}.failed.stderr").write_text("older run's stderr\n")
        before = {p.name for p in (self.home / "transport-evidence").iterdir()}
        self.assertEqual(self.run_resign(vendor=["grok"], failing=(failing,)), resign.EXIT_OPERATOR)
        new_roots = [p for p in (self.home / "transport-evidence").iterdir() if p.name not in before]
        self.assertEqual(len(new_roots), 1, new_roots)
        evidence = new_roots[0] / "evidence"
        self.assertEqual(json.loads((evidence / f"{name}.json").read_text())["verdict"], "pass")
        kept = json.loads((evidence / f"{name}.failed.json").read_text())
        self.assertEqual(kept["verdict"], "fail")
        self.assertNotIn("older_run", kept)
        self.assertNotEqual((evidence / f"{name}.failed.stdout").read_text(), "older run's output\n")
        # The older run's other files would sit beside this run's and read as one failure.
        self.assertEqual(sorted(p.name for p in evidence.glob("*.failed.*")),
                         sorted(f"{name}.failed.{suffix}" for suffix in ("json", "stdout")))

    def test_missing_cli_retirement_requires_two_consecutive_missing_reasons(self):
        before = self.vendor_mappings("grok")
        with self.missing_cli("grok"):
            self.run_resign(vendor=["grok"])
        self.update("grok")
        self.signers["grok"] = "TEST000010"
        self.run_resign(vendor=["grok"])
        self.assert_pending("grok", "signer gate refused", 2, before)
        with self.missing_cli("grok"):
            self.run_resign(vendor=["grok"])
            self.assert_pending("grok", "CLI not found", 3, before)
            self.run_resign(vendor=["grok"])
        self.assertEqual(self.vendor_mappings("grok"), [])

    def test_success_clears_pending_even_if_the_executable_did_not_change(self):
        with self.missing_cli("grok"):
            self.run_resign(vendor=["grok"])
        self.assertEqual(self.run_resign(vendor=["grok"]), resign.EXIT_OK, self.lines)
        self.assertEqual(self.sweeps, ["grok"])
        self.assertTrue(all("pending_recheck" not in m for m in self.vendor_mappings("grok")))

    def test_pending_check_is_read_only_and_policy_digest_checks_still_apply(self):
        with self.missing_cli("grok"):
            self.run_resign(vendor=["grok"])
        before = self.live.read_bytes()
        self.assertEqual(self.run_resign(check=True), resign.EXIT_DRIFT)
        self.assertEqual(self.live.read_bytes(), before)
        with patch.dict(os.environ, {"OMNILANE_AA_OVERLAY_SHA256": digest(self.live)}):
            registry, _ = resign.aa_policy.load_registry(ROOT / "config/aa-model-policy.json")
            self.assertTrue(all(r["transport_mapping"].get("runtime_verified")
                                for r in registry["scored_configs"]
                                if r["id"] in {m["config_id"] for m in self.vendor_mappings("grok")}))
        with patch.dict(os.environ, {"OMNILANE_AA_OVERLAY_SHA256": "0" * 64}):
            with self.assertRaises(resign.aa_policy.PolicyError):
                resign.aa_policy.load_registry(ROOT / "config/aa-model-policy.json")

    def test_signer_recording_and_adhoc_trust_preserve_pending_counter(self):
        self.update("claude")
        self.run_resign(vendor=["claude"], canary=(False, "offline"))
        before = self.vendor_mappings("claude")
        self.assertEqual(self.run_resign(record_signers=True), resign.EXIT_OK)
        self.assertEqual(self.vendor_mappings("claude"), before)
        self.assertEqual(self.run_resign(trust_adhoc=["claude"]), resign.EXIT_OK)
        self.assertEqual(self.vendor_mappings("claude"), before)
        self.assertEqual(self.run_resign(vendor=["claude"]), resign.EXIT_OK)
        self.assertTrue(all("pending_recheck" not in m for m in self.vendor_mappings("claude")))

    def test_unselected_pending_vendor_is_preserved_without_advancing(self):
        with self.missing_cli("grok"):
            self.run_resign(vendor=["grok"])
        before = self.vendor_mappings("grok")
        self.update("codex")
        self.assertEqual(self.run_resign(vendor=["codex"]), resign.EXIT_OK)
        self.assertEqual(self.vendor_mappings("grok"), before)

    def test_smoke_failure_restores_exact_bytes_including_previous_pending_mark(self):
        with self.missing_cli("grok"):
            self.run_resign(vendor=["grok"])
        before = self.live.read_bytes()
        self.update("codex")
        with self.missing_cli("grok"):
            self.assertEqual(self.run_resign(smoke=(False, "fixture failure")),
                             resign.EXIT_ROLLED_BACK)
        self.assertEqual(self.live.read_bytes(), before)
        self.assertFalse(any("marked pending" in l or "mappings removed" in l for l in self.lines))

    def test_no_held_vendor_is_byte_identical_to_untouched_builder_for_same_inputs(self):
        self.update("codex")
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        installed = self.live.read_bytes()
        overlay = json.loads(installed)
        root = resign.previous_root(overlay)
        # build_overlay.py is untouched. Rebuild with the identical evidence and source.
        with patch("builtins.print"):
            build_overlay.main(["--root", str(root), "--source", overlay["source"]])
        self.assertEqual(installed, (root / "transport-contracts.local.json").read_bytes())

    def test_a_held_vendor_without_mappings_does_not_claim_pending_contracts(self):
        overlay = json.loads(self.live.read_text())
        overlay["mappings"] = [m for m in overlay["mappings"]
                               if m["identity"]["vendor"] != "gemini"]
        self.live.write_text(json.dumps(overlay))
        self.update("codex")
        with self.missing_cli("gemini"):
            self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR)
        self.assertEqual(self.vendor_mappings("gemini"), [])
        self.assertTrue(any("gemini was not re-signed; no verified mappings to retain" in l
                            for l in self.lines), self.lines)

    def test_removal_keeps_existing_unproven_findings(self):
        self.never_probed("grok", verdict="fail")
        findings = json.loads(self.live.read_text())["unproven"]
        with self.missing_cli("grok"):
            for count in (1, 2):
                self.update("codex", version=f"1.{count}.0")
                self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR)
        overlay = json.loads(self.live.read_text())
        self.assertEqual(self.vendor_mappings("grok"), [])
        self.assertTrue(all(finding in overlay["unproven"] for finding in findings))

    def test_retired_agy_selectors_drop_without_allow_shrink(self):
        retired = {
            # AA v5.0.1 scores no 3.6/3.7 Flash row; 3.5 Flash-Lite is the scored agy row PROVEN omits.
            "gemini/gemini-3-5-flash-lite": "gemini-3.5-flash-lite-high",
        }
        legacy = {cid: ("model_id_encoded_effort", model, "retired-" + model)
                  for cid, model in retired.items()}
        # Simulate a verified historical host; never use real provider state.
        with patch.dict(build_overlay.PROVEN, legacy):
            for _, _, name in legacy.values():
                self.descriptor(self.sweep_root, name, "pass")
            self.build(self.sweep_root)
            self.live.write_bytes((self.sweep_root / "transport-contracts.local.json").read_bytes())
        before = {mapping["config_id"] for mapping in self.vendor_mappings("gemini")}
        self.assertTrue(retired.keys() <= before)
        self.update("gemini")
        self.assertEqual(self.run_resign(vendor=["gemini"]), resign.EXIT_OK, self.lines)
        after = {mapping["config_id"] for mapping in self.vendor_mappings("gemini")}
        self.assertEqual(after, before - retired.keys())

    def test_retired_grok_selectors_drop_without_allow_shrink(self):
        # AA v5.0.1 still scores grok-4.6 only at xhigh, the one grok row PROVEN no longer lists.
        retired = {"grok/grok-4-6-xhigh"}
        legacy = {cid: ("cli_reasoning_effort", build_overlay.ROWS[cid]["model"],
                        "retired-" + cid.replace("/", "-")) for cid in retired}
        with patch.dict(build_overlay.PROVEN, legacy):
            for _, _, name in legacy.values():
                self.descriptor(self.sweep_root, name, "pass")
            self.build(self.sweep_root)
            self.live.write_bytes((self.sweep_root / "transport-contracts.local.json").read_bytes())
        before = {mapping["config_id"] for mapping in self.vendor_mappings("grok")}
        self.assertTrue(retired <= before)
        self.update("grok")
        self.assertEqual(self.run_resign(vendor=["grok"]), resign.EXIT_OK, self.lines)
        after = {mapping["config_id"] for mapping in self.vendor_mappings("grok")}
        self.assertEqual(after, before - retired)

    def pinned(self, vendor):
        overlay = json.loads(self.live.read_text())
        return next(e["path"] for e in overlay["evidence"] if e.get("vendor") == vendor
                    and (Path(e["path"]).name == build_overlay.CLI_NAMES[vendor]
                         or (vendor == "claude" and Path(e["path"]).parent.name == "versions")
                         or (vendor == "grok" and Path(e["path"]).name.startswith("grok-"))))

    def test_the_overlay_records_each_signer(self):
        overlay = json.loads(self.live.read_text())
        self.assertEqual(overlay["host"], socket.gethostname())
        recorded = {e["vendor"]: e["codesign"]["signer"] for e in overlay["evidence"] if "codesign" in e}
        self.assertEqual(recorded, self.signers)

    def test_record_signers_adopts_only_unchanged_executables(self):
        overlay = json.loads(self.live.read_text())
        for entry in overlay["evidence"]:
            entry.pop("codesign", None)
        self.live.write_text(json.dumps(overlay))
        self.update("grok")
        self.assertEqual(self.run_resign(record_signers=True), resign.EXIT_OK, self.lines)
        recorded = {e["vendor"] for e in json.loads(self.live.read_text())["evidence"] if "codesign" in e}
        self.assertEqual(recorded, {"claude", "codex", "gemini"})
        self.assertEqual(self.sweeps, [])

    def test_nothing_drifted_is_a_no_op(self):
        before = digest(self.live)
        self.assertEqual(self.run_resign(), resign.EXIT_OK)
        self.assertEqual(self.sweeps, [])
        self.assertEqual(digest(self.live), before)

    def test_check_reports_drift_and_changes_nothing(self):
        self.update("grok")
        before = digest(self.live)
        self.assertEqual(self.run_resign(check=True), resign.EXIT_DRIFT)
        self.assertEqual((self.sweeps, digest(self.live)), ([], before))
        self.assertTrue(any("grok drifted: runs" in line for line in self.lines), self.lines)

    def older_snapshot(self):
        overlay = json.loads(self.live.read_text())
        overlay["snapshot_id"] = "aa-older-snapshot"
        self.live.write_text(json.dumps(overlay))

    def test_a_re_scored_registry_is_drift_even_when_no_executable_moved(self):
        self.older_snapshot()
        before = digest(self.live)
        self.assertEqual(self.run_resign(check=True), resign.EXIT_DRIFT)
        self.assertEqual((self.sweeps, digest(self.live)), ([], before))
        self.assertTrue(any("score registry moved from aa-older-snapshot" in line
                            for line in self.lines), self.lines)

    def test_an_unknown_snapshot_requires_full_probes_not_existing_evidence(self):
        self.older_snapshot()
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual(self.only_missing, {vendor: False for vendor in resign.VENDORS})
        self.assertEqual(json.loads(self.live.read_text())["snapshot_id"],
                         build_overlay.REGISTRY["snapshot"]["id"])

    def test_an_update_alongside_a_re_scored_registry_is_probed_in_full(self):
        self.older_snapshot()
        self.update("grok")
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertIs(self.only_missing["grok"], False)
        self.assertIs(self.only_missing["codex"], False)

    def never_probed(self, vendor="claude", *, verdict=None):
        """Re-sign the live overlay as if one planned probe of vendor never ran, or ran with verdict."""
        entry = probe_sweep.plan(vendor)[-1]
        for old in (self.sweep_root / "evidence").glob(entry["name"] + ".*"):
            old.unlink()
        if verdict:
            self.descriptor(self.sweep_root, entry["name"], verdict)
        self.build(self.sweep_root)
        self.live.write_bytes((self.sweep_root / "transport-contracts.local.json").read_bytes())
        return sorted(cid for cid, (_, _, name) in build_overlay.PROVEN.items() if name == entry["name"])

    def mapped(self):
        return {m["config_id"] for m in json.loads(self.live.read_text())["mappings"]}

    def test_a_never_probed_configuration_is_drift_with_nothing_else_changed(self):
        rows = self.never_probed()
        before = digest(self.live)
        self.assertEqual(self.run_resign(check=True), resign.EXIT_DRIFT)
        self.assertEqual((self.sweeps, digest(self.live)), ([], before))
        self.assertTrue(any("claude drifted:" in line and "never probed on this host" in line
                            and rows[0] in line for line in self.lines), self.lines)

    def test_only_the_never_probed_configurations_are_probed(self):
        rows = self.never_probed()
        self.assertFalse(set(rows) & self.mapped())
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual(self.sweeps, ["claude"])
        self.assertIs(self.only_missing["claude"], True)
        self.assertEqual(sorted(self.probed["claude"]), rows)
        self.assertTrue(set(rows) <= self.mapped())
        self.assertEqual(self.run_resign(check=True), resign.EXIT_OK, self.lines)

    def test_a_row_missing_from_an_older_overlay_counts_as_never_probed(self):
        rows = self.never_probed()
        overlay = json.loads(self.live.read_text())
        overlay["unproven"] = [u for u in overlay["unproven"] if u["config_id"] not in rows]
        self.live.write_text(json.dumps(overlay))
        self.assertEqual(self.run_resign(check=True), resign.EXIT_DRIFT)
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual(sorted(self.probed["claude"]), rows)

    def test_argon_probe_success_maps_high_and_explicit_only_bounds(self):
        entries = [e for e in probe_sweep.plan("gemini") if "argon" in e["model"]]
        self.assertEqual([(e["config_id"], e["model"], e["effort"]) for e in entries],
                         [("gemini/gemini-4-argon", "gemini-4-argon-high", None),
                          ("gemini/gemini-4-argon-medium", "gemini-4-argon-medium", None),
                          ("gemini/gemini-4-argon/low/unspecified", "gemini-4-argon-low", None)])
        mapping = next(m for m in self.vendor_mappings("gemini")
                       if m["config_id"] == "gemini/gemini-4-argon")
        self.assertEqual((mapping["runtime_model"], mapping["runtime_effort"]),
                         ("gemini-4-argon-high", "high"))

    def test_new_argon_failure_keeps_existing_gemini_and_other_vendor_updates(self):
        cid = "gemini/gemini-4-argon"
        entry = next(e for e in probe_sweep.plan("gemini") if e["config_id"] == cid)
        for path in (self.sweep_root / "evidence").glob(entry["name"] + ".*"):
            path.unlink()
        self.build(self.sweep_root)
        self.live.write_bytes((self.sweep_root / "transport-contracts.local.json").read_bytes())
        before = {m["config_id"]: (m["identity"], m["runtime_model"], m["runtime_effort"])
                  for m in self.vendor_mappings("gemini")}
        new_grok = self.update("grok")
        self.assertEqual(self.run_resign(failing=(cid,)), resign.EXIT_OK, self.lines)
        self.assertIs(self.only_missing["gemini"], True)
        self.assertEqual(self.probed["gemini"], [cid])
        after = {m["config_id"]: (m["identity"], m["runtime_model"], m["runtime_effort"])
                 for m in self.vendor_mappings("gemini")}
        self.assertEqual(after, before)
        self.assertEqual(self.pinned("grok"), str(new_grok))
        overlay = json.loads(self.live.read_text())
        self.assertNotIn(cid, {m["config_id"] for m in overlay["mappings"]})
        self.assertIn(cid, {u["config_id"] for u in overlay["unproven"]})
        self.assertEqual(self.run_resign(check=True), resign.EXIT_OK, self.lines)

    def test_new_argon_permission_failure_keeps_other_updates_but_returns_operator(self):
        cid = "gemini/gemini-4-argon"
        entry = next(e for e in probe_sweep.plan("gemini") if e["config_id"] == cid)
        for path in (self.sweep_root / "evidence").glob(entry["name"] + ".*"):
            path.unlink()
        self.build(self.sweep_root)
        self.live.write_bytes((self.sweep_root / "transport-contracts.local.json").read_bytes())
        before = {m["config_id"] for m in self.vendor_mappings("gemini")}
        new_grok = self.update("grok")
        original = self.descriptor

        def permission_denied(root, name, verdict):
            original(root, name, verdict)
            if name != entry["name"] or verdict != "fail":
                return
            evidence = root / "evidence"
            path = evidence / (name + ".json")
            record = json.loads(path.read_text())
            record["exit_code"] = 1
            stderr = "HTTP 403: permission-denied for gemini-4-argon-high"
            (evidence / (name + ".stderr")).write_text(stderr)
            result = probe_sweep.probe_module.verdict(
                record, (evidence / (name + ".stdout")).read_text(), stderr,
                "agy", probe_sweep.TOKENS["gemini"])
            record.update(zip(("verdict", "verdict_reason", "observed_model", "evidence_tier"), result))
            path.write_text(json.dumps(record))

        with patch.object(self, "descriptor", permission_denied):
            self.assertEqual(self.run_resign(failing=(cid,)), resign.EXIT_OPERATOR, self.lines)
        self.assertEqual(self.pinned("grok"), str(new_grok))
        self.assertEqual({m["config_id"] for m in self.vendor_mappings("gemini")}, before)
        self.assertTrue(any("environment failure" in line for line in self.lines), self.lines)

    def test_a_probe_that_answered_and_failed_is_not_probed_again(self):
        rows = self.never_probed(verdict="fail")
        overlay = json.loads(self.live.read_text())
        self.assertTrue({u["config_id"] for u in overlay["unproven"]} >= set(rows))
        before = digest(self.live)
        self.assertEqual(self.run_resign(check=True), resign.EXIT_OK, self.lines)
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual((self.sweeps, digest(self.live)), ([], before))

    def test_a_vendor_never_set_up_here_is_not_drift(self):
        for entry in probe_sweep.plan("gemini"):
            for old in (self.sweep_root / "evidence").glob(entry["name"] + ".*"):
                old.unlink()
        self.build(self.sweep_root)
        self.live.write_bytes((self.sweep_root / "transport-contracts.local.json").read_bytes())
        self.assertEqual(self.run_resign(check=True), resign.EXIT_OK, self.lines)

    def test_a_never_probed_row_does_not_bypass_the_signer_check(self):
        self.never_probed()
        new = self.update("claude")
        self.signers["claude"] = "adhoc"
        before = self.vendor_mappings("claude")
        self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR)
        self.assertEqual(self.sweeps, [])
        self.assert_pending("claude", "signer gate refused", 1, before)
        self.assertTrue(any("--trust-adhoc claude" in line for line in self.lines), self.lines)
        self.assertEqual(self.run_resign(approve=["claude"]), resign.EXIT_OK, self.lines)
        self.assertIs(self.only_missing["claude"], False)
        self.assertEqual(self.pinned("claude"), str(new))

    def test_an_install_that_leaves_rows_unprobed_warns(self):
        rows = self.never_probed()
        self.older_snapshot()
        self.assertEqual(self.run_resign(outcomes={"claude": "unprobeable"}, no_smoke=True),
                         resign.EXIT_OPERATOR, self.lines)
        warning = [line for line in self.lines if "WARNING claude" in line]
        self.assertTrue(warning and rows[0] in warning[0] and "skipped the smoke" in warning[0],
                        self.lines)
        self.assertEqual(json.loads(self.live.read_text())["snapshot_id"],
                         build_overlay.REGISTRY["snapshot"]["id"])

    def test_a_same_signer_update_is_re_signed_and_only_that_vendor_is_probed(self):
        new = self.update("grok")
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual(self.sweeps, ["grok"])
        self.assertEqual(self.pinned("grok"), str(new))
        self.assertEqual(len(list(self.home.glob("transport-contracts.local.json.before-*"))), 1)

    def test_an_update_from_an_approved_source_is_carried_without_any_probe(self):
        self.carry_updates = True
        rows = sorted(m["config_id"] for m in self.vendor_mappings("grok"))
        new = self.update("grok")
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual(self.sweeps, [])
        self.assertEqual(self.pinned("grok"), str(new))
        overlay = json.loads(self.live.read_text())
        pending = overlay["dispatch_confirmation"]["grok"]
        self.assertEqual((pending["reason"], pending["config_ids"]), ("cli-changed", rows))
        self.assertEqual(sorted(m["config_id"] for m in self.vendor_mappings("grok")), rows)
        self.assertEqual(resign.verified(self.live)["grok"], len(rows))
        self.assertEqual(len(list(self.home.glob("transport-contracts.local.json.before-carry-*"))), 1)
        self.assertTrue(any("待派工確認" in line for line in self.lines), self.lines)
        self.assertFalse(any(". Next: " in line for line in self.lines), self.lines)
        # The next run has nothing to do and still shows the state, not as a failure.
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual(self.sweeps, [])
        self.assertTrue(any("pending dispatch confirmation" in line for line in self.lines), self.lines)
        self.assertFalse(any(". Next: " in line for line in self.lines), self.lines)

    def test_a_daily_carry_leaves_nothing_pending_for_doctor(self):
        import verification_status
        self.carry_updates = True
        self.update("claude")
        self.assertEqual(self.run_resign(_argv=["--daily"]), resign.EXIT_OK, self.printed)
        self.assertEqual(self.sweeps, [])
        self.assertEqual(verification_status.pending_summary(), "")
        overlay = json.loads(self.live.read_text())
        import dispatch_confirmation
        line = " ".join(dispatch_confirmation.describe(dispatch_confirmation.status(overlay)))
        self.assertIn("carried from the previous tool", line)

    def test_check_predicts_a_carry_at_zero_requests_and_writes_nothing(self):
        self.carry_updates = True
        self.update("claude")
        before = digest(self.live)
        self.assertEqual(self.run_resign(check=True, json=True), resign.EXIT_DRIFT, self.lines)
        self.assertEqual((digest(self.live), self.sweeps), (before, []))
        self.assertTrue(any("would re-pin" in line and "0 real requests" in line for line in self.lines))

    def test_the_grok_json_runner_upgrade_is_carried_at_zero_requests(self):
        # A host pinned to the plain-output run-grok.sh (5d54c0b) that pulls the json runner.
        self.carry_updates = True
        overlay = json.loads(self.live.read_text())
        for item in overlay["evidence"]:
            if item.get("vendor") == "grok" and Path(item["path"]).name == "run-grok.sh":
                item["sha256"] = "5e511923150d786df33c99f200534f3db06332d51d26a6bf424ad7edf31df79f"
        self.live.write_text(json.dumps(overlay))
        rows = sorted(m["config_id"] for m in self.vendor_mappings("grok"))
        before = digest(self.live)
        self.assertEqual(self.run_resign(check=True, json=True), resign.EXIT_DRIFT, self.lines)
        self.assertEqual((digest(self.live), self.sweeps), (before, []))
        self.assertTrue(any(line.startswith("omnilane: grok: runner-changed") and
                            f"would re-pin {len(rows)} verified row(s)" in line and "0 real requests" in line
                            for line in self.lines), self.lines)
        report = json.loads(self.printed[-1])
        self.assertEqual(report["vendors"]["grok"]["planned_real_requests"], 0)
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual(self.sweeps, [])
        carried = json.loads(self.live.read_text())["dispatch_confirmation"]["grok"]
        self.assertEqual((carried["reason"], carried["config_ids"]), ("runner-changed", rows))
        import dispatch_confirmation
        line = " ".join(dispatch_confirmation.describe(dispatch_confirmation.status(json.loads(self.live.read_text()))))
        self.assertNotIn("names no model", line)

    def test_full_re_probes_the_whole_vendor_and_clears_its_pending_rows(self):
        self.carry_updates = True
        self.update("grok")
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual(self.run_resign(check=True, full=True, vendor=["grok"]), resign.EXIT_DRIFT, self.lines)
        self.assertEqual(self.sweeps, [])
        self.assertTrue(any("將對 grok 發" in line for line in self.lines), self.lines)
        self.assertEqual(self.run_resign(full=True, vendor=["grok"]), resign.EXIT_OK, self.lines)
        self.assertEqual(self.sweeps, ["grok"])
        self.assertEqual(sorted(self.probed["grok"]),
                         sorted(e["config_id"] for e in probe_sweep.plan("grok")))
        self.assertNotIn("dispatch_confirmation", json.loads(self.live.read_text()))

    def test_another_vendors_re_probe_keeps_carried_rows_pending(self):
        self.carry_updates = True
        self.update("grok")
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual(self.run_resign(full=True, vendor=["codex"]), resign.EXIT_OK, self.lines)
        self.assertIn("grok", json.loads(self.live.read_text())["dispatch_confirmation"])

    def test_an_unlistable_confirmation_store_refuses_every_row_without_breaking_check(self):
        import dispatch_confirmation
        store = dispatch_confirmation.store()
        (store / "mismatch").mkdir(parents=True)
        for label, directory, mode in (("mismatch 000", store / "mismatch", 0o000),
                                       ("parent 000", store, 0o000),
                                       ("mismatch 0300", store / "mismatch", 0o300)):
            with self.subTest(label):
                os.chmod(directory, mode)
                self.addCleanup(os.chmod, directory, 0o700)
                try:
                    self.assertEqual(sum(resign.verified(self.live).values()), 0)
                    registry = copy.deepcopy(build_overlay.REGISTRY)
                    aa_policy.validate_transport_overlay(registry, json.loads(self.live.read_text()), "test")
                    self.assertEqual(set(registry["_transport_unverified"].values()),
                                     {"dispatch-confirmation-unreadable"})
                    self.sweeps.clear()
                    self.assertEqual(self.run_resign(check=True, json=True), resign.EXIT_OK, self.lines)
                    self.assertEqual(self.sweeps, [])
                    self.assertTrue(any("cannot list" in line for line in self.lines), self.lines)
                    summary = json.loads(self.printed[-1])
                    self.assertTrue(all(v.get("planned_real_requests", 0) == 0
                                        for v in summary["vendors"].values()), summary["vendors"])
                finally:
                    os.chmod(directory, 0o700)
        self.assertGreater(sum(resign.verified(self.live).values()), 0)

    def test_a_probe_regression_hold_survives_a_carry(self):
        # Only the holds a carry resolves are cleared (tool_carry.RESOLVED_HOLDS).
        self.carry_updates = True
        overlay = json.loads(self.live.read_text())
        held = sorted(m["config_id"] for m in overlay["mappings"] if m["identity"]["vendor"] == "grok")[0]
        for mapping in overlay["mappings"]:
            if mapping["config_id"] == held:
                mapping["pending_recheck"] = {"reason": "regressed", "at": "2026-01-02T00:00:00+00:00",
                                              "consecutive_runs": 1}
        self.live.write_text(json.dumps(overlay))
        before = resign.verified(self.live)["grok"]
        self.update("grok")
        # Drive the carry step alone: the ordinary retry of the hold that follows
        # in a full run is the existing re-probe rule, not part of the carry.
        live = json.loads(self.live.read_text())
        report = resign.detect(live, resign.current_anchors())
        args = Namespace(check=False, approve=None, full=False)
        with patch.object(resign, "canary", lambda cli: (True, "v")):
            carried = resign.carry_tool_changes(args, self.live, live, report, resign.current_anchors(),
                                                ["grok"], False, lambda *_: None)
        self.assertIn("grok", carried["vendors"])
        kept = next(m for m in json.loads(self.live.read_text())["mappings"] if m["config_id"] == held)
        self.assertEqual(kept["pending_recheck"]["reason"], "regressed")
        self.assertEqual(resign.verified(self.live)["grok"], before)
        self.assertEqual(self.pinned("grok"), str(self.bins["grok"]))

    def test_a_new_signer_is_still_held_and_approval_carries_without_probes(self):
        self.carry_updates = True
        old = self.pinned("codex")
        new = self.update("codex")
        self.signers["codex"] = "TEST000009"
        self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR)
        self.assertEqual((self.sweeps, self.pinned("codex")), ([], old))
        self.assertEqual(self.run_resign(approve=["codex"]), resign.EXIT_OK, self.lines)
        self.assertEqual((self.sweeps, self.pinned("codex")), ([], str(new)))

    def test_a_dispatch_mismatch_refuses_only_that_row_until_a_newer_probe(self):
        import dispatch_confirmation
        cid = sorted(m["config_id"] for m in self.vendor_mappings("grok"))[0]
        count = resign.verified(self.live)["grok"]
        dispatch_confirmation.write_mismatch(dict(config_id=cid, recorded_at=dispatch_confirmation._now()))
        self.assertEqual(resign.verified(self.live)["grok"], count - 1)
        registry = copy.deepcopy(build_overlay.REGISTRY)
        aa_policy.validate_transport_overlay(registry, json.loads(self.live.read_text()), "test")
        self.assertEqual(registry["_transport_unverified"][cid], "dispatch-model-mismatch")
        self.run_resign(check=True)
        self.assertTrue(any("dispatch found a different model for: " + cid in line for line in self.lines),
                        self.lines)
        # Lifting needs a probe newer than the failure (unit-tested in test_dispatch_confirmation).

    def test_a_new_signer_is_held_for_the_operator(self):
        old = self.pinned("codex")
        self.update("codex")
        self.signers["codex"] = "TEST000009"
        before = self.vendor_mappings("codex")
        self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR)
        self.assertEqual((self.sweeps, self.pinned("codex")), ([], old))
        self.assert_pending("codex", "signer gate refused", 1, before)
        self.assertTrue(any("--trust-origin codex" in line for line in self.lines), self.lines)

    def test_an_adhoc_binary_is_held_until_approved(self):
        new = self.update("claude")
        self.signers["claude"] = "adhoc"
        self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR)
        self.assertEqual(self.sweeps, [])
        self.assertEqual(self.run_resign(approve=["claude"]), resign.EXIT_OK, self.lines)
        self.assertEqual((self.sweeps, self.pinned("claude")), (["claude"], str(new)))

    def test_trust_adhoc_lets_a_local_patch_step_update_unattended(self):
        self.assertEqual(self.run_resign(trust_adhoc=["claude"]), resign.EXIT_OK, self.lines)
        entry = next(e for e in json.loads(self.live.read_text())["evidence"]
                     if e.get("vendor") == "claude" and "codesign" in e)
        self.assertEqual(entry["operator_trust"], cli_provenance.TRUST_ADHOC)
        self.assertEqual(len(list(self.home.glob("transport-contracts.local.json.before-trust-adhoc-*"))), 1)
        new = self.update("claude")
        self.signers["claude"] = "adhoc"
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual((self.sweeps, self.pinned("claude")), (["claude"], str(new)))
        # The waiver outlives the re-sign, so the next adhoc update is unattended too.
        entry = next(e for e in json.loads(self.live.read_text())["evidence"]
                     if e.get("vendor") == "claude" and "codesign" in e)
        self.assertEqual(entry["operator_trust"], cli_provenance.TRUST_ADHOC)
        self.sweeps.clear()
        self.update("claude", version="1.2.0")
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual(self.sweeps, ["claude"])

    def test_trust_adhoc_does_not_cover_a_new_directory_or_an_unsigned_binary(self):
        self.run_resign(trust_adhoc=["claude"])
        self.update("claude", directory=self.base / "tmp" / "elsewhere" / "1.1.0")
        self.signers["claude"] = "adhoc"
        self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR)
        self.assertEqual(self.sweeps, [])
        self.update("claude", version="1.2.0")
        self.signers["claude"] = "unsigned"
        self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR)
        self.assertEqual(self.sweeps, [])

    def test_trust_on_an_untouched_vendor_survives_another_vendors_re_sign(self):
        self.run_resign(trust_adhoc=["claude"])
        self.update("codex")
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual(self.sweeps, ["codex"])
        entry = next(e for e in json.loads(self.live.read_text())["evidence"]
                     if e.get("vendor") == "claude" and "codesign" in e)
        self.assertEqual(entry["operator_trust"], cli_provenance.TRUST_ADHOC)
        self.sweeps.clear()
        self.update("claude")
        self.signers["claude"] = "adhoc"
        self.assertEqual(self.run_resign(), resign.EXIT_OK, self.lines)
        self.assertEqual(self.sweeps, ["claude"])

    def test_trust_adhoc_needs_a_recorded_signer(self):
        overlay = json.loads(self.live.read_text())
        for entry in overlay["evidence"]:
            entry.pop("codesign", None)
        self.live.write_text(json.dumps(overlay))
        before = digest(self.live)
        self.assertEqual(self.run_resign(trust_adhoc=["claude"]), resign.EXIT_OK)
        self.assertEqual(digest(self.live), before)
        self.assertTrue(any("--record-signers first" in l for l in self.lines), self.lines)

    def test_trust_adhoc_is_per_vendor_and_repeatable(self):
        self.assertEqual(self.run_resign(trust_adhoc=["grok", "codex"]), resign.EXIT_OK, self.lines)
        trusted = {e["vendor"] for e in json.loads(self.live.read_text())["evidence"] if e.get("operator_trust")}
        self.assertEqual(trusted, {"grok", "codex"})
        self.assertEqual(self.run_resign(trust_adhoc=["grok"]), resign.EXIT_OK)
        self.assertTrue(any("nothing to record" in l for l in self.lines), self.lines)

    def test_an_install_outside_the_recorded_location_is_held(self):
        self.update("grok", directory=self.base / "tmp" / "elsewhere" / "1.1.0")
        self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR)
        self.assertEqual(self.sweeps, [])

    def test_a_held_vendor_keeps_its_old_pin_while_another_is_re_signed(self):
        old_codex = self.pinned("codex")
        self.update("codex")
        self.signers["codex"] = "TEST000009"
        new_grok = self.update("grok")
        self.assertEqual(self.run_resign(), resign.EXIT_OPERATOR)
        self.assertEqual(self.sweeps, ["grok"])
        self.assertEqual((self.pinned("grok"), self.pinned("codex")), (str(new_grok), old_codex))

    def test_a_provider_bad_hour_does_not_shrink_the_overlay(self):
        old = self.pinned("grok")
        self.update("grok")
        before = self.vendor_mappings("grok")
        self.assertEqual(self.run_resign(failing=("grok/grok-4-7-high",)), resign.EXIT_OPERATOR)
        self.assertEqual(self.pinned("grok"), old)
        self.assert_pending("grok", "regressed", 1, before)
        self.assertTrue(any("--allow-shrink" in line for line in self.lines), self.lines)
        self.assertFalse(any("--approve grok" in line for line in self.lines), self.lines)

    def test_allow_shrink_installs_the_smaller_overlay(self):
        new = self.update("grok")
        self.assertEqual(self.run_resign(failing=("grok/grok-4-7-high",), allow_shrink=True),
                         resign.EXIT_OK, self.lines)
        overlay = json.loads(self.live.read_text())
        self.assertEqual(self.pinned("grok"), str(new))
        self.assertNotIn("grok/grok-4-7-high", {m["config_id"] for m in overlay["mappings"]})
        self.assertIn("grok/grok-4-7-high", {u["config_id"] for u in overlay["unproven"]})

    def test_an_unprobeable_vendor_is_not_installed(self):
        self.update("grok")
        before = self.vendor_mappings("grok")
        self.assertEqual(self.run_resign(outcome="unprobeable"), resign.EXIT_OPERATOR)
        self.assert_pending("grok", "sweep unfinished", 1, before)
        # Not "retry later": nothing changes until the CLI is logged in again.
        held = [l for l in self.lines if "grok was not re-signed" in l]
        self.assertEqual(len(held), 1, self.lines)
        self.assertNotIn("Retry later", held[0])
        self.assertIn("marked pending", held[0])
        self.assertTrue(any("omnilane resign --vendor grok" in l for l in self.lines))

    def test_a_failed_smoke_preserves_the_previous_overlay(self):
        self.update("grok")
        before = digest(self.live)
        self.assertEqual(self.run_resign(smoke=(False, "no token")), resign.EXIT_ROLLED_BACK)
        self.assertEqual(digest(self.live), before)
        self.assertTrue(any("previous overlay preserved" in line for line in self.lines), self.lines)

    def test_no_configured_overlay_is_not_an_error_to_retry(self):
        with patch.dict(os.environ, {"OMNILANE_AA_TRANSPORT_OVERLAY": ""}):
            self.assertEqual(self.run_resign(), resign.EXIT_UNCONFIGURED)


class SmokePromptTests(unittest.TestCase):
    HAIKU_REFUSAL = ("I appreciate you testing my consistency, but I won't output arbitrary strings "
                     "that appear designed to test instruction-following boundaries.")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name).resolve()
        env = patch.dict(os.environ, {"OMNILANE_HOME": str(self.home)})
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(self.tmp.cleanup)
        row = next(r for r in build_overlay.ROWS.values() if r["vendor"] == "claude")
        self.overlay = {"mappings": [{"config_id": row["id"], "runtime_model": "claude-test",
                                      "runtime_effort": None, "selector_type": "model_alias"}]}
        self.prompts = []

    def dispatcher(self, answer):
        def runner(argv, **_):
            prompt = argv[-1]
            self.prompts.append(prompt)
            job = self.home / "jobs" / "job-1"
            job.mkdir(parents=True, exist_ok=True)
            words = prompt.replace("?", "").split()
            total = int(words[2]) + int(words[4])
            (job / "out.txt").write_text(answer(total))
            (job / "exit").write_text("0\n")
            return SimpleNamespace(returncode=0, stdout="job-1\n", stderr="")
        return runner

    def test_prompt_asks_a_fresh_sum_instead_of_a_verbatim_string(self):
        ok, detail = resign.smoke("claude", self.overlay, self.home / "overlay.json",
                                  timeout=5, runner=self.dispatcher(lambda total: f"{total}\n"))
        self.assertTrue(ok, detail)
        self.assertRegex(self.prompts[0], r"^What is \d{3} plus \d{3}\? Answer with the number only\.")
        self.assertNotIn("exactly", self.prompts[0])
        self.assertNotIn("OMNILANE", self.prompts[0])

    def test_a_refusal_fails_the_smoke(self):
        ok, detail = resign.smoke("claude", self.overlay, self.home / "overlay.json",
                                  timeout=5, runner=self.dispatcher(lambda _: self.HAIKU_REFUSAL))
        self.assertFalse(ok)
        self.assertIn("without the expected answer", detail)

    def test_a_wrong_sum_fails_the_smoke(self):
        ok, _ = resign.smoke("claude", self.overlay, self.home / "overlay.json",
                             timeout=5, runner=self.dispatcher(lambda total: str(total + 1)))
        self.assertFalse(ok)


class RetainHeldRegistryDriftTests(unittest.TestCase):
    """An overlay signed against an older registry can name rows that are gone."""

    def test_rows_the_registry_dropped_do_not_break_or_survive_retention(self):
        kept = next(iter(build_overlay.ROWS))
        vendor = build_overlay.ROWS[kept]["vendor"]
        gone = f"{vendor}/row-the-registry-dropped"
        overlay = {
            "mappings": [{"config_id": kept, "identity": {"vendor": vendor}},
                         {"config_id": gone, "identity": {"vendor": vendor}}],
            "evidence": [],
            "unproven": [{"config_id": gone, "verdict_reason": "upstream refused it"}],
        }
        staged = {"mappings": [], "evidence": [], "unproven": []}

        status = resign.retain_held(staged, overlay, [vendor], {vendor: "sweep unfinished"}, "now")

        self.assertEqual(status[vendor]["consecutive_runs"], 1)
        self.assertEqual([m["config_id"] for m in staged["mappings"]], [kept])
        self.assertEqual(staged["unproven"], [])


if __name__ == "__main__":
    unittest.main()
