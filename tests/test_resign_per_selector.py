"""Selector-level resign contracts through real policy/CLI code and offline probes."""
from __future__ import annotations

import offline_env  # noqa: F401
import copy
from collections import UserDict
import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import nullcontext, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from shutil import which as system_which
from unittest.mock import patch

import test_resign as existing
import test_doctor_diagnostics as diagnostics
import test_probe_retry as retry_fixture
import aa_policy
import build_overlay
import probe
import probe_sweep
import probe_failure
import resign
import tool_carry
import selector_recheck
import verification_status
import transport_compat
from test_cov3_verification_status import StatusHome

ROOT = existing.ROOT
QUOTA = ("error: Individual quota reached. Please upgrade your subscription to increase "
         "your limits. Resets in 37h16m12s.")


class SelectorFixture:
    descriptor = existing.ResignTests.descriptor
    build = existing.ResignTests.build
    vendor_of = existing.ResignTests.vendor_of
    facts = existing.ResignTests.facts
    update = existing.ResignTests.update
    doctor = diagnostics.DoctorDiagnosticsTests.doctor

    def setUp(self):
        existing.ResignTests.setUp(self)
        self.entries = probe_sweep.plan("gemini")
        self.failures = {e["config_id"]: "quota" for e in self.entries if "claude" in e["model"]}
        # 13 measured Gemini selectors, one proxy and six Claude quota fixtures.
        self.assertEqual((len(self.entries), len(self.failures)), (20, 6))
        self.calls = []
        self.lines = []
        self.smoke_calls = []

    def sweep(self, vendor, root, *, only_missing=False, run_probe=None, **kwargs):
        passed, failed = [], []
        for entry in probe_sweep.plan(vendor):
            path = root / "evidence" / f"{entry['name']}.json"
            if only_missing and path.is_file():
                continue
            self.calls.append(entry["config_id"])
            kind = self.failures.get(entry["config_id"])
            self.descriptor(root, entry["name"], "fail" if kind == "missing-token" else "pass")
            if kind and kind != "missing-token":
                record = json.loads(path.read_text())
                stdout = (path.with_suffix(".stdout")).read_text()
                stderr = QUOTA if kind == "quota" else ""
                record["exit_code"] = 3 if kind == "quota" else 0
                extra = {"cli_log": "model\twrong-model\n"} if kind == "wrong-model" else {}
                if kind == "quota":
                    stdout = ""
                verdict = probe.verdict(record, stdout, stderr, "agy", probe_sweep.TOKENS[vendor], extra)
                record.update(zip(("verdict", "verdict_reason", "observed_model", "evidence_tier"), verdict))
                path.write_text(json.dumps(record))
                path.with_suffix(".stdout").write_text(stdout)
                path.with_suffix(".stderr").write_text(stderr)
                path.with_suffix(".cli_log").write_text(extra.get("cli_log", ""))
            record = json.loads(path.read_text())
            (passed if record["verdict"] == "pass" else failed).append(entry["config_id"])
        return dict(vendor=vendor, outcome="done", detail="offline fixture", passed=passed, failed=failed)

    def run_case(self, *flags, smoke=None, all_vendors=False, interactive=True, now=None):
        self.lines = []
        self.args_summary = None
        def checked_smoke(vendor, overlay, path):
            self.smoke_calls.append((vendor, copy.deepcopy(overlay), path))
            return (True, "offline smoke") if smoke is None else smoke
        output = io.StringIO()
        clock_context = patch.object(probe_failure, "datetime", wraps=datetime) if now else nullcontext()
        # These cases exercise the whole-vendor re-probe machinery that a tool
        # change used to trigger and `resign --full` still uses; with the carry
        # disabled resign takes exactly that path. Default-carry tests opt in.
        full_context = (patch.object(tool_carry, "reason", lambda *a: None)
                        if not self.carry_updates else nullcontext())
        with patch.object(probe_sweep, "sweep", self.sweep), full_context, \
                patch.object(resign, "canary", return_value=(True, "fixture version")), \
                patch.object(resign, "smoke", side_effect=checked_smoke), \
                patch.object(sys.stdin, "isatty", return_value=interactive), \
                patch("sys.stderr", io.StringIO()) as err, redirect_stdout(output), clock_context as clock:
            if clock is not None:
                clock.now.return_value = now
            result = resign.main([*(["--vendor", "gemini"] if not all_vendors else []), "--json", *flags])
        self.lines = err.getvalue().splitlines()
        self.summary = json.loads(output.getvalue()) if output.getvalue() else {}
        return result

    def overlay(self):
        return json.loads(self.live.read_text())

    def pending(self):
        return {u["config_id"]: u for u in self.overlay().get("unproven", []) if u.get("pending_recheck")}

    def decision(self, entry):
        registry, digest = aa_policy.load_registry(ROOT / "config/aa-model-policy.json")
        caller = max(registry["scored_configs"], key=lambda r: r["score"])
        return aa_policy.decide(registry, digest, vendor="gemini", model=entry["model"], effort=None,
                                caller={"caller": aa_policy._row_identity(caller), "inherited_ceiling": 100},
                                caller_sha256="offline")

    def cli_environment(self):
        env = dict(os.environ)
        for vendor, path in self.bins.items():
            env["AGY_BIN" if vendor == "gemini" else f"{vendor.upper()}_BIN"] = str(path)
        env["PATH"] = os.pathsep.join([str(p.parent) for p in self.bins.values()] + [env["PATH"]])
        env.pop("OMNILANE_AA_OPERATOR_ASSERTED_HUMAN", None)
        return env


class ExplicitSelectorReprobeTests(SelectorFixture, unittest.TestCase):
    """Exercise the maintenance entry point against a complete host-local fixture."""

    cid = "claude/claude-opus-5-5-medium"

    def setUp(self):
        super().setUp()
        self.entry = next(x for x in probe_sweep.plan("claude") if x["config_id"] == self.cid)
        self.set_original("fail")
        self.before = self.live.read_bytes()
        self.answers = ["pass"]
        self.on_probe = None
        self.on_smoke = None

    def set_original(self, outcome):
        self.descriptor(self.sweep_root, self.entry["name"], outcome)
        self.build(self.sweep_root)
        self.live.write_bytes((self.sweep_root / "transport-contracts.local.json").read_bytes())

    def invoke(self, cid=None, vendor="claude", *, check=False):
        def probe_stub(name, argv, *, root, **kwargs):
            self.calls.append((name, argv))
            if self.on_probe:
                self.on_probe()
            self.descriptor(root, name, self.answers.pop(0))
            return json.loads((root / "evidence" / (name + ".json")).read_text())

        def smoke_stub(vendor, overlay, path, *, config_id):
            self.smoke_calls.append((config_id, path))
            self.assertNotEqual(path, self.live)
            self.assertEqual(overlay, json.loads(path.read_bytes()))
            self.assertEqual(self.live.read_bytes(), self.before)
            backup, = self.live.parent.glob(self.live.name + ".before-*")
            self.assertEqual(backup.read_bytes(), self.before)
            return self.on_smoke() if self.on_smoke else (True, "offline dispatch")

        with patch.object(probe_sweep.probe_module, "probe", side_effect=probe_stub), \
                patch.object(resign, "canary", return_value=(True, "fixture")), \
                patch.object(resign, "smoke", side_effect=smoke_stub), \
                patch.object(sys.stdin, "isatty", return_value=False), \
                patch("sys.stderr", io.StringIO()) as err, redirect_stdout(io.StringIO()) as out:
            flags = ["--vendor", vendor, "--reprobe-selector", cid or self.cid, "--json"]
            rc = resign.main(flags + (["--check"] if check else []))
        self.output = err.getvalue()
        self.report = json.loads(out.getvalue()) if out.getvalue() else {}
        return rc

    def test_success_checks_exact_row_and_preserves_every_sibling(self):
        self.assertEqual(self.invoke(), 0, self.output)
        self.assertEqual([c[0] for c in self.calls], [self.entry["name"]])
        self.assertEqual(self.calls[0][1], probe_sweep.command("claude", self.entry["model"], self.entry["effort"]))
        self.assertEqual(self.smoke_calls, [(self.cid, Path(self.report["sweep_root"]) / self.live.name)])
        before, after = json.loads(self.before), self.overlay()
        for key in ("mappings", "unproven"):
            siblings = lambda obj: [r for r in obj[key] if r["config_id"] != self.cid]
            self.assertEqual(siblings(before), siblings(after))
        self.assertTrue(any(m["config_id"] == self.cid for m in after["mappings"]))
        self.assertFalse(any(u["config_id"] == self.cid for u in after["unproven"]))
        counts = self.report["verified"]
        self.assertEqual(counts["after"], dict(counts["before"], claude=counts["before"]["claude"] + 1))

    def test_read_only_preview_prices_probe_dispatch_and_possible_retry(self):
        original_dirs = sorted(self.home.rglob("*"))
        self.assertEqual(self.invoke(check=True), resign.EXIT_DRIFT, self.output)
        budget = self.report["vendors"]["claude"]
        self.assertEqual((budget["planned_probe_requests"], budget["planned_smoke_requests"],
                          budget["planned_real_requests"], budget["max_real_requests"]), (1, 1, 2, 3))
        self.assertEqual((self.calls, self.smoke_calls), ([], []))
        self.assertEqual(sorted(self.home.rglob("*")), original_dirs)
        self.assertEqual(self.live.read_bytes(), self.before)

    def test_claude_repeat_only_on_wrong_answer_and_retains_first_attempt(self):
        self.answers = ["fail", "pass"]
        self.assertEqual(self.invoke(), 0, self.output)
        self.assertEqual([n for n, _ in self.calls], [self.entry["name"]] * 2)
        root = existing.Path(self.report["sweep_root"])
        self.assertTrue((root / "retried" / (self.entry["name"] + ".first-attempt.stdout")).is_file())

    def test_remains_negative_after_second_failure_and_saves_reason(self):
        self.answers = ["fail", "fail"]
        self.assertEqual(self.invoke(), resign.EXIT_OPERATOR)
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(self.smoke_calls, [])
        self.assertEqual(self.live.read_bytes(), self.before)
        root = existing.Path(self.report["sweep_root"])
        self.assertEqual(json.loads((root / "evidence" / (self.entry["name"] + ".json")).read_text())
                         ["verdict_reason"], "missing-expected-token")
        self.assertIn("missing-expected-token", self.output)

    def test_target_and_sibling_failure_keep_their_separate_proof(self):
        sibling = next(e for e in probe_sweep.plan("claude") if e["config_id"] != self.cid)
        self.descriptor(self.sweep_root, sibling["name"], "fail")
        self.build(self.sweep_root)
        self.live.write_bytes((self.sweep_root / self.live.name).read_bytes())
        self.before = self.live.read_bytes()
        before_row = next(u for u in self.overlay()["unproven"] if u["config_id"] == sibling["config_id"])
        self.assertEqual(self.invoke(), 0, self.output)
        after = self.overlay()
        self.assertEqual(next(u for u in after["unproven"] if u["config_id"] == sibling["config_id"]), before_row)
        pinned = probe_failure.pinned_failures(after)
        self.assertIn(sibling["config_id"], pinned)
        self.assertNotIn(self.cid, pinned)
        import selector_reprobe
        selected, _, _ = selector_reprobe.select(after, "claude", sibling["config_id"])
        self.assertEqual(selected, sibling)

    def test_untrusted_new_positive_claim_preserves_negative(self):
        write = self.descriptor
        def forged(root, name, outcome):
            write(root, name, "fail")
            path = root / "evidence" / (name + ".json")
            data = json.loads(path.read_bytes())
            data.update(verdict="pass", verdict_reason="ok")
            path.write_text(json.dumps(data))
        self.descriptor = forged
        self.assertEqual(self.invoke(), resign.EXIT_ROLLED_BACK)
        self.assertEqual(self.live.read_bytes(), self.before)
        self.assertEqual(self.smoke_calls, [])

    def test_real_smoke_pins_id_and_uses_controller_ceiling(self):
        self.set_original("pass")
        def capture(argv, **kwargs):
            self.assertEqual(argv[argv.index("--target-config") + 1], self.cid)
            self.assertNotIn("--operator-asserted-human", argv)
            self.assertNotIn("OMNILANE_AA_OPERATOR_ASSERTED_HUMAN", kwargs["env"])
            self.assertEqual(argv[argv.index("--effort") + 1], self.entry["effort"])
            self.calls.append(argv)
            return subprocess.CompletedProcess(argv, 1, "", "fixture stops before transport")
        with patch.dict(os.environ, {"OMNILANE_AA_OPERATOR_ASSERTED_HUMAN": "1"}):
            ok, _ = resign.smoke("claude", self.overlay(), self.live, runner=capture, config_id=self.cid)
        self.assertFalse(ok)
        self.assertEqual(len(self.calls), 1)

    def test_unknown_or_wrong_vendor_never_probes(self):
        for cid, vendor, diagnostic in (("claude/unknown", "claude", "unknown"), (self.cid, "gemini", "belongs")):
            with self.subTest(vendor=vendor):
                self.assertEqual(self.invoke(cid, vendor), resign.EXIT_OPERATOR)
                self.assertIn(diagnostic, self.output)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.live.read_bytes(), self.before)

    def test_exact_smoke_keeps_default_or_encoded_effort_off_the_vendor_command(self):
        for vendor, cid in (("codex", "codex/gpt-6-1-terra-non-reasoning"),
                            ("gemini", "gemini/claude-opus-5-5-medium")):
            with self.subTest(vendor=vendor):
                selector_type, model, _ = build_overlay.PROVEN[cid]
                overlay = {"mappings": [{"config_id": cid, "runtime_model": model,
                                         "runtime_effort": None, "selector_type": selector_type}]}
                with patch("subprocess.run") as runner:
                    runner.return_value = subprocess.CompletedProcess([], 1, "", "offline")
                    resign.smoke(vendor, overlay, self.live, runner=runner, config_id=cid)
                runner.assert_called_once()
                argv = runner.call_args.args[0]
                self.assertIn("--effort", argv)
                self.assertEqual(argv[argv.index("--effort") + 1], "-")
                self.assertEqual(argv[argv.index("--target-config") + 1], cid)

    def test_current_mapping_never_probes(self):
        self.set_original("pass")
        self.assertEqual(self.invoke(), resign.EXIT_OPERATOR)
        self.assertIn("already", self.output)
        self.assertEqual(self.calls, [])

    def test_environment_or_never_probed_is_ineligible(self):
        path = self.sweep_root / "evidence" / (self.entry["name"] + ".json")
        record = json.loads(path.read_text())
        record.update(timed_out=True, verdict_reason="timeout")
        path.write_text(json.dumps(record))
        for state in ("timeout", "not probed"):
            with self.subTest(state=state):
                if state == "not probed":
                    path.unlink()
                self.build(self.sweep_root)
                self.live.write_bytes((self.sweep_root / self.live.name).read_bytes())
                self.assertEqual(self.invoke(), resign.EXIT_OPERATOR)
                self.assertIn("no current conclusive failure", self.output)
                self.assertEqual(self.calls, [])

    def test_changed_signer_is_rejected_without_any_probe(self):
        self.signers["claude"] = "TEST000999"
        self.update("claude")
        self.assertEqual(self.invoke(), resign.EXIT_OPERATOR)
        self.assertIn("signer", self.output.lower())
        self.assertEqual(self.calls, [])
        self.assertEqual(self.live.read_bytes(), self.before)

    def test_probe_requires_anchored_negative_evidence(self):
        manifest = self.sweep_root / "probe-manifest.json"
        obj = json.loads(manifest.read_text())
        del obj["failed_probe_runs"][self.cid]
        manifest.write_text(json.dumps(obj))
        overlay = self.overlay()
        next(a for a in overlay["evidence"] if a["path"] == str(manifest))["sha256"] = resign.sha256(manifest)
        self.live.write_text(json.dumps(overlay))
        self.assertNotEqual(self.invoke(), 0)
        self.assertIn("no complete anchored negative evidence", self.output)
        self.assertEqual(self.calls, [])

    def test_live_change_during_probe_is_preserved(self):
        other = self.before + b"\n"
        self.on_probe = lambda: self.live.write_bytes(other)
        self.assertEqual(self.invoke(), resign.EXIT_ROLLED_BACK)
        self.assertEqual(self.live.read_bytes(), other)
        self.assertEqual(self.smoke_calls, [])

    def test_failed_staged_dispatch_leaves_exact_original_bytes(self):
        self.on_smoke = lambda: (False, "offline failure")
        self.assertEqual(self.invoke(), resign.EXIT_ROLLED_BACK)
        self.assertEqual(self.smoke_calls, [(self.cid, Path(self.report["sweep_root"]) / self.live.name)])
        self.assertEqual(self.live.read_bytes(), self.before)

    def test_third_party_edit_during_smoke_survives_failure(self):
        other = self.before + b"\n\n"
        def edit():
            self.live.write_bytes(other)
            return False, "offline failed"
        self.on_smoke = edit
        self.assertEqual(self.invoke(), resign.EXIT_ROLLED_BACK)
        self.assertEqual(self.live.read_bytes(), other)

    def offline_dispatch_environment(self, *, wrong_selector=None):
        with patch("shutil.which", system_which):
            env, network_attempts = offline_env.isolated_environment(self.base / "shell", os.environ["PATH"])
        env.update(OMNILANE_HOME=str(self.home), OMNILANE_AA_TRANSPORT_OVERLAY=str(self.live))
        env.pop("OMNILANE_AA_OPERATOR_ASSERTED_HUMAN", None)
        for vendor, path in self.bins.items():
            env["AGY_BIN" if vendor == "gemini" else f"{vendor.upper()}_BIN"] = str(path)
            path.write_text("#!/bin/sh\nexit 97\n")
            path.chmod(0o755)
        trace = self.base / "provider-invocations"
        self.bins["claude"].write_text("""#!/usr/bin/env python3
import json, os, re, sys
from pathlib import Path
argv = sys.argv[1:]
if argv == ["--version"]:
    print("1.0.0 (Claude Code)")
    sys.exit(0)
model = argv[argv.index("--model") + 1]
kind = argv[argv.index("--output-format") + 1]
with Path(FIXTURE_TRACE_PATH).open("a") as out:
    effort = argv[argv.index("--effort") + 1] if "--effort" in argv else "-"
    print(kind, model, effort, file=out)
# Probes and dispatches both ask for JSON now; a dispatch is the smoke sum.
asked = re.search(r"What is ([0-9]+) plus ([0-9]+)", argv[-1])
if kind == "json" and asked:
    billed = os.environ.get("FIXTURE_DISPATCH_MODEL") or model
    print(json.dumps({"result": str(int(asked.group(1)) + int(asked.group(2))), "modelUsage": {billed: {}}}))
elif kind == "json":
    observed = "other-fixture-model" if (model, effort) == FIXTURE_WRONG_SELECTOR else model
    print(json.dumps({"result": "CLAUDE_SELECTOR_OK", "modelUsage": {observed: {}}}))
else:
    sys.exit(97)
""".replace("FIXTURE_TRACE_PATH", repr(str(trace))).replace("FIXTURE_WRONG_SELECTOR", repr(wrong_selector)))
        caller = self.base / "caller.json"
        registry = build_overlay.REGISTRY
        identity = max(registry["scored_configs"], key=lambda r: r["score"])
        caller.write_text(json.dumps(dict(schema_version=1, kind="model", snapshot_id=registry["snapshot"]["id"],
                                           caller=aa_policy._row_identity(identity), inherited_ceiling=identity["score"])))
        env["OMNILANE_AA_CALLER_CONTEXT"] = str(caller)
        return env, network_attempts, trace

    def test_shell_entry_to_runner_uses_only_local_fixture_programs(self):
        env, network_attempts, trace = self.offline_dispatch_environment()
        build = subprocess.run([sys.executable, str(ROOT / "scripts/lib/build_overlay.py"),
                                "--root", str(self.sweep_root)], env=env, capture_output=True, text=True, timeout=20)
        self.assertEqual(build.returncode, 0, build.stderr)
        self.live.write_bytes((self.sweep_root / self.live.name).read_bytes())
        result = subprocess.run(["/bin/bash", str(ROOT / "bin/omnilane"), "resign", "--vendor", "claude",
                                 "--reprobe-selector", self.cid, "--json"], cwd=self.base, env=env,
                                capture_output=True, text=True, timeout=55)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertTrue(data["installed"])
        self.assertTrue(data["smoke"]["claude"]["ok"])
        self.assertEqual(trace.read_text().splitlines(), [
            kind + " " + self.entry["model"] + " " + self.entry["effort"] for kind in ("json", "json")])
        self.assertFalse(network_attempts.exists())
        # The smoke dispatch went through dispatch.sh and confirmed its row's model.
        ledger = [json.loads(line) for line in
                  (self.home / "dispatch-confirmation" / "ledger.jsonl").read_text().splitlines()]
        self.assertEqual([(r["status"], r["requested_model"], r["evidence_tier"]) for r in ledger],
                         [("match", self.entry["model"], "billed-model")])

    def test_a_dispatch_answered_by_another_model_is_withheld_and_refuses_the_row(self):
        env, network_attempts, trace = self.offline_dispatch_environment()
        build = subprocess.run([sys.executable, str(ROOT / "scripts/lib/build_overlay.py"),
                                "--root", str(self.sweep_root)], env=env, capture_output=True, text=True, timeout=20)
        self.assertEqual(build.returncode, 0, build.stderr)
        self.live.write_bytes((self.sweep_root / self.live.name).read_bytes())
        mapping = next(m for m in self.overlay()["mappings"] if m["identity"]["vendor"] == "claude"
                       and m["runtime_effort"] and m["config_id"] != self.cid)
        command = ["bash", str(ROOT / "scripts/dispatch.sh"), "--target-config", mapping["config_id"],
                   "--transport-overlay", str(self.live), "--timeout", "30",
                   "--vendor", "claude", "--model", mapping["runtime_model"], "--effort", mapping["runtime_effort"],
                   "consult", "What is 2 plus 3? Answer with the number only."]
        first = subprocess.run(command, env=dict(env, FIXTURE_DISPATCH_MODEL="other-fixture-model"),
                               cwd=self.base, capture_output=True, text=True, timeout=60)
        self.assertNotEqual(first.returncode, 0, first.stderr)
        job = max((self.home / "jobs").iterdir(), key=lambda p: p.name)
        self.assertEqual((job / "exit").read_text().strip(), "1")
        self.assertEqual((job / "out.txt.withheld").read_text(), "5\n")
        self.assertIn("answered as other-fixture-model", (job / "out.txt").read_text())
        self.assertNotIn("5\n", (job / "out.txt").read_text())
        # Writer and gate resolve the same OMNILANE_HOME.
        import dispatch_confirmation
        with patch.dict(os.environ, {"OMNILANE_HOME": str(self.home)}):
            self.assertIn(mapping["config_id"], dispatch_confirmation.mismatches())
            os.environ["OMNILANE_AA_TRANSPORT_OVERLAY"] = str(self.live)
            os.environ.pop("OMNILANE_AA_OVERLAY_SHA256", None)
            registry, digest = aa_policy.load_registry(ROOT / "config/aa-model-policy.json")
            caller = max(registry["scored_configs"], key=lambda r: r["score"])
            refusal = aa_policy.decide(registry, digest, vendor="claude", model=mapping["runtime_model"],
                                       effort=mapping["runtime_effort"],
                                       caller={"caller": aa_policy._row_identity(caller), "inherited_ceiling": 100},
                                       caller_sha256="offline")
        self.assertFalse(refusal["allowed"])
        self.assertEqual(refusal["dispatch_mismatch_config_ids"], [mapping["config_id"]])
        self.assertEqual(refusal["next_command"], "omnilane resign --vendor claude --full")
        second = subprocess.run(command, env=env, cwd=self.base, capture_output=True, text=True, timeout=60)
        self.assertNotEqual(second.returncode, 0)
        self.assertEqual(len(trace.read_text().splitlines()), 1, "the refused row must not reach the CLI")
        self.assertFalse(network_attempts.exists())

    def install_historical_overlay(self, env):
        self.descriptor(self.sweep_root, self.entry["name"], "pass")
        # A historical host cannot have saved evidence for the new 5.6 selectors.
        unused = self.base / "later-claude-proofs"
        unused.mkdir()
        for entry in probe_sweep.plan("claude"):
            if entry["model"] in ("claude-opus-5-6", "claude-sonnet-5-6"):
                for path in (self.sweep_root / "evidence").glob(entry["name"] + ".*"):
                    path.rename(unused / path.name)
        # Build the historical fixture with the same fake CLI and platform
        # signing facts that the unmocked CLI below will see.
        bootstrap = """
import sys
sys.path.insert(0, sys.argv[1])
import build_overlay, transport_compat
snapshot = "aa-v5.0.1-2026-11-19-v3"
rows = transport_compat.archive()[0]["snapshots"][snapshot]["rows"]
build_overlay.REGISTRY = dict(build_overlay.REGISTRY, snapshot={"id": snapshot}, scored_configs=rows)
build_overlay.ROWS = {row["id"]: row for row in rows}
build_overlay.main(["--root", sys.argv[2]])
"""
        build = subprocess.run([sys.executable, "-c", bootstrap, str(ROOT / "scripts/lib"),
                                str(self.sweep_root)], env=env, capture_output=True, text=True, timeout=20)
        self.assertEqual(build.returncode, 0, build.stderr)
        original = (self.sweep_root / self.live.name).read_bytes()
        self.live.write_bytes(original)
        return original

    def test_executable_migrates_old_registry_with_just_one_offline_dispatch(self):
        env, network_attempts, trace = self.offline_dispatch_environment()
        original = self.install_historical_overlay(env)
        command = ["/bin/bash", str(ROOT / "bin/omnilane"), "resign", "--vendor", "claude", "--json"]
        preview = subprocess.run(command + ["--check"], env=env, cwd=self.base, capture_output=True, text=True, timeout=30)
        self.assertEqual(preview.returncode, resign.EXIT_DRIFT, preview.stderr)
        budget = json.loads(preview.stdout)["vendors"]["claude"]
        self.assertEqual((len(budget["locally_reverified_config_ids"]), len(budget["carried_config_ids"]),
                          budget["planned_probe_requests"], budget["planned_real_requests"]), (5, 20, 10, 11))
        self.assertFalse(trace.exists())
        self.assertEqual(self.live.read_bytes(), original)
        run = subprocess.run(command, env=env, cwd=self.base, capture_output=True, text=True, timeout=55)
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        self.assertTrue(result["installed"])
        self.assertEqual(result["verified"]["after"]["claude"], 35)
        self.assertTrue(result["smoke"]["claude"]["ok"])
        self.assertEqual(self.overlay()["snapshot_id"], build_overlay.REGISTRY["snapshot"]["id"])
        calls = trace.read_text().splitlines()
        self.assertEqual(len(calls), 11)
        self.assertCountEqual(calls[:-1], [f"json claude-{family}-5-6 {effort}"
                                          for family in ("opus", "sonnet")
                                          for effort in ("max", "xhigh", "high", "medium", "low")])
        self.assertFalse(network_attempts.exists())

    def test_executable_installs_new_verified_rows_and_records_wrong_model(self):
        mythos = [entry for entry in probe_sweep.plan("claude") if "mythos" in entry["config_id"]]
        self.assertEqual(len(mythos), 5)
        failed = mythos[0]
        env, network_attempts, trace = self.offline_dispatch_environment(
            wrong_selector=(failed["model"], failed["effort"]))
        unused = self.base / "unused-fixture-proofs"
        unused.mkdir()
        for entry in mythos:
            for path in (self.sweep_root / "evidence").glob(entry["name"] + ".*"):
                path.rename(unused / path.name)
        self.install_historical_overlay(env)
        command = ["/bin/bash", str(ROOT / "bin/omnilane"), "resign", "--vendor", "claude", "--json"]
        for flags, expected_requests in (([], 16), (["--allow-shrink"], 0)):
            with self.subTest(flags=flags):
                before_trace = trace.read_text().splitlines() if trace.exists() else []
                preview = subprocess.run(command + flags + ["--check"], env=env, cwd=self.base,
                                         capture_output=True, text=True, timeout=30)
                self.assertEqual(preview.returncode, resign.EXIT_DRIFT if expected_requests else resign.EXIT_OK,
                                 preview.stderr)
                budget = json.loads(preview.stdout)["vendors"]["claude"]
                self.assertEqual(budget["planned_real_requests"], expected_requests)
                run = subprocess.run(command + flags, env=env, cwd=self.base,
                                     capture_output=True, text=True, timeout=55)
                self.assertEqual(run.returncode, resign.EXIT_OK, run.stderr)
                result = json.loads(run.stdout)
                self.assertEqual(result["installed"], bool(expected_requests))
                self.assertIn(failed["config_id"], result["deterministic_failures"]["claude"])
                calls = trace.read_text().splitlines()[len(before_trace):]
                self.assertEqual(len(calls), budget["planned_real_requests"])
                self.assertLessEqual(len(calls), budget["max_real_requests"])
                self.assertCountEqual([line.split()[0] for line in calls], ["json"] * expected_requests)
                mappings = {m["config_id"] for m in self.overlay()["mappings"] if m["identity"]["vendor"] == "claude"}
                self.assertEqual(len(mappings), 34)
                self.assertNotIn(failed["config_id"], mappings)
        self.assertFalse(network_attempts.exists())

    def test_cli_requires_one_vendor_and_rejects_unattended_modes(self):
        with patch.object(resign, "resign") as run, patch("sys.stderr", io.StringIO()):
            for flags in ([], ["--vendor", "claude", "--vendor", "codex"],
                          ["--vendor", "claude", "--daily"], ["--vendor", "claude", "--no-smoke"]):
                with self.subTest(flags=flags):
                    with self.assertRaises(SystemExit) as stopped:
                        resign.main(["--reprobe-selector", self.cid, *flags])
                    self.assertEqual(stopped.exception.code, 2)
            run.assert_not_called()
            with patch.object(verification_status, "run_daily") as daily, self.assertRaises(SystemExit) as stopped:
                resign.main(["--daily", "--vendor", "claude", "--reprobe-selector=" + self.cid])
            self.assertEqual(stopped.exception.code, 2)
            daily.assert_not_called()

    def test_single_row_keeps_daily_inventory_after_failure_and_success(self):
        status = verification_status.status_path()
        self.assertTrue(status.is_relative_to(self.base))
        status.parent.mkdir(parents=True, exist_ok=True)
        previous = b'{"version":1,"vendors":{"gemini":{"condition":"pending"}}}\n'
        status.write_bytes(previous)
        self.answers = ["fail", "fail", "pass"]
        for expected in (resign.EXIT_OPERATOR, resign.EXIT_OK):
            self.assertEqual(self.invoke(), expected, self.output)
            self.assertEqual(status.read_bytes(), previous)


class SelectorResignTests(SelectorFixture, unittest.TestCase):
    def engine_changed_overlay(self, *, keep_current_additions=False):
        return retry_fixture.old_engine_overlay(self.overlay(), keep_current_additions=keep_current_additions)

    def test_current_snapshot_engine_change_is_reported_for_every_affected_vendor(self):
        overlay = self.engine_changed_overlay()
        report = resign.detect(overlay, resign.current_anchors())
        counts = {vendor: sum(m["identity"]["vendor"] == vendor for m in overlay["mappings"])
                  for vendor in resign.VENDORS}
        for vendor, count in counts.items():
            self.assertGreater(count, 0)
            self.assertTrue(report[vendor]["drifted"], report[vendor])
            self.assertEqual(report[vendor]["engine_reprobe_count"], count)
            saved = {m["config_id"] for m in overlay["mappings"] if m["identity"]["vendor"] == vendor}
            self.assertEqual(set(report[vendor]["engine_reprobe_ids"]), saved)
            self.assertEqual(set(report[vendor]["unprobed"]), {r["config_id"] for r in probe_sweep.plan(vendor)})
        never_probed = set(report["claude"]["unprobed"]) - set(report["claude"]["engine_reprobe_ids"])
        self.assertTrue({"claude/claude-mythos-5-2" + tail for tail in ("", "-low", "-medium", "-high", "-xhigh")}
                        <= never_probed)

        self.live.write_text(json.dumps(overlay))
        self.assertEqual(self.run_case("--check", all_vendors=True), resign.EXIT_DRIFT, self.lines)
        for vendor, count in counts.items():
            self.assertEqual(self.summary["vendors"][vendor]["engine_reprobe_count"], count)

    def test_default_engine_change_carries_saved_proofs_and_probes_only_new_rows(self):
        # The new engine already re-judged every saved raw proof when the overlay
        # loaded; only rows that never had a proof cost a request.
        self.carry_updates = True
        overlay = self.engine_changed_overlay()
        report = resign.detect(overlay, resign.current_anchors())
        carried = {v: set(report[v]["engine_reprobe_ids"]) for v in resign.VENDORS}
        never = {cid for v in resign.VENDORS for cid in set(report[v]["unprobed"]) - carried[v]}
        self.live.write_text(json.dumps(overlay))
        self.assertEqual(self.run_case("--check", all_vendors=True), resign.EXIT_DRIFT, self.lines)
        for vendor in resign.VENDORS:
            self.assertNotIn("engine_reprobe_count", self.summary["vendors"][vendor])
        self.assertEqual(self.overlay(), overlay)
        self.run_case(all_vendors=True)
        self.assertCountEqual(set(self.calls), never)
        pending = self.overlay()["dispatch_confirmation"]
        for vendor in resign.VENDORS:
            self.assertIn("engine-changed", pending[vendor]["reason"])
            self.assertEqual(set(pending[vendor]["config_ids"]) & carried[vendor], carried[vendor])

    def test_no_flag_engine_change_reprobes_and_installs_fixture_overlay(self):
        overlay = self.engine_changed_overlay()
        self.live.write_text(json.dumps(overlay))
        original_sha = resign.sha256(self.live)
        # Existing deterministic fixture failures remain findings; all current plan rows
        # must still be invoked because none of the old-engine proof can be reused.
        self.assertEqual(self.run_case(all_vendors=True), resign.EXIT_PARTIAL, self.lines)
        expected = [entry["config_id"] for vendor in resign.VENDORS
                    for entry in probe_sweep.plan(vendor)]
        self.assertCountEqual(self.calls, expected)
        self.assertNotEqual(resign.sha256(self.live), original_sha)
        self.assertEqual(resign.verified(self.live)["claude"],
                         sum(1 for entry in probe_sweep.plan("claude")
                             if entry["config_id"] not in self.failures))

    def test_unrecognized_contract_digest_still_returns_host_configuration_error(self):
        overlay = self.engine_changed_overlay(keep_current_additions=True)
        overlay["mappings"][0]["transport_contract_digest"] = "0" * 64
        self.live.write_text(json.dumps(overlay))
        self.assertEqual(self.run_case("--check", all_vendors=True), resign.EXIT_HOST_CONFIG, self.lines)
        self.assertEqual(self.calls, [])

    def test_mutation_disabling_engine_change_recognition_restores_old_failure(self):
        overlay = self.engine_changed_overlay(keep_current_additions=True)
        self.live.write_text(json.dumps(overlay))
        with patch.object(aa_policy, "_known_archived_engine_change", return_value=False):
            self.assertEqual(self.run_case("--check", all_vendors=True), resign.EXIT_HOST_CONFIG, self.lines)
            self.assertEqual(self.calls, [])
            self.assertFalse(any(report.get("engine_reprobe_count")
                                 for report in self.summary.get("vendors", {}).values()))

    def assert_archive_mismatch_refused(self, mutate_snapshot, mutate_overlay=None):
        overlay = self.engine_changed_overlay(keep_current_additions=True)
        # Choose a selector present in every historical engine archive.
        config_id = "claude/claude-opus-5-5-high"
        self.assertIn(config_id, {m["config_id"] for m in overlay["mappings"]})
        archive, archive_sha = transport_compat.archive()
        historical_engine = retry_fixture.previous_engine_snapshot(overlay)["engine"]
        changed_archive = copy.deepcopy(archive)
        changed = 0
        for snapshot in changed_archive["snapshots"].values():
            if snapshot.get("engine") == historical_engine:
                mutate_snapshot(snapshot, config_id)
                changed += 1
        self.assertGreater(changed, 0)
        if mutate_overlay is not None:
            mutate_overlay(overlay, changed_archive, historical_engine, config_id)
        self.live.write_text(json.dumps(overlay))
        with patch.object(transport_compat, "archive", return_value=(changed_archive, archive_sha)):
            self.assertEqual(self.run_case("--check", all_vendors=True),
                             resign.EXIT_HOST_CONFIG, self.lines)
        self.assertEqual(self.calls, [])

    def test_archived_selector_mismatch_is_refused_without_probe(self):
        def change_selector(snapshot, config_id):
            snapshot["selectors"][config_id]["runtime_model"] += "-mismatch"

        def match_mutated_archive_digest(overlay, archive, engine, config_id):
            selector = next(snapshot["selectors"][config_id]
                            for snapshot in archive["snapshots"].values()
                            if snapshot.get("engine") == engine)
            mapping = next(item for item in overlay["mappings"] if item["config_id"] == config_id)
            mapping["transport_contract_digest"] = transport_compat.digest(
                dict(version=transport_compat.VERSION, engine=engine, selector=selector))

        self.assert_archive_mismatch_refused(change_selector, match_mutated_archive_digest)

    def test_archived_row_contract_mismatch_is_refused_without_probe(self):
        def change_row(snapshot, config_id):
            row = next(row for row in snapshot["rows"] if row["id"] == config_id)
            row["model"] += "-mismatch"

        self.assert_archive_mismatch_refused(change_row)

    def test_mapping_selector_must_match_source_before_old_engine_recheck(self):
        overlay = self.engine_changed_overlay(keep_current_additions=True)
        mapping = next(item for item in overlay["mappings"]
                       if item["selector_type"] == "cli_reasoning_effort")
        # Both types are valid on their own; only the archive pins which one was proved.
        mapping["selector_type"] = "model_and_effort"
        self.live.write_text(json.dumps(overlay))
        self.assertEqual(self.run_case("--check", all_vendors=True),
                         resign.EXIT_HOST_CONFIG, self.lines)
        self.assertEqual(self.calls, [])

    def test_held_old_engine_vendors_are_unverified_and_visible_to_check_and_doctor(self):
        self.live.write_text(json.dumps(self.engine_changed_overlay()))
        self.assertEqual(self.run_case(), resign.EXIT_PARTIAL, self.lines)
        counts = resign.verified(self.live)
        self.assertEqual(counts["claude"], 0)
        self.assertEqual(counts["codex"], 0)
        self.assertEqual(counts["grok"], 0)
        self.assertEqual(counts["gemini"], len(probe_sweep.plan("gemini")) - len(self.failures))

        self.assertEqual(self.run_case("--check", all_vendors=True), resign.EXIT_DRIFT, self.lines)
        for vendor in ("claude", "codex", "grok"):
            row = self.summary["vendors"][vendor]
            self.assertEqual(len(row["unprobed"]), len(probe_sweep.plan(vendor)), row)
            self.assertNotIn("engine_reprobe_count", row)
            self.assertTrue(any("never probed on this host" in reason for reason in row["reasons"]))

        self.doctor_env = self.cli_environment()
        doctor = self.doctor("omnilane doctor", "--json")
        text = doctor.stdout + doctor.stderr
        self.assertIn("recorded unproven", text)
        self.assertIn("omnilane resign --vendor claude", text)
        self.assertNotIn("verified mappings: claude 20", text)

    def test_unfinished_vendor_loses_old_engine_verified_count(self):
        self.live.write_text(json.dumps(self.engine_changed_overlay()))
        sweep = self.sweep

        def fail_claude(vendor, root, **kwargs):
            result = sweep(vendor, root, **kwargs)
            if vendor == "claude":
                result.update(outcome="failed", detail="fixture: sweep failed", passed=[], failed=[])
            return result

        self.sweep = fail_claude
        self.assertEqual(self.run_case(all_vendors=True), resign.EXIT_OPERATOR, self.lines)
        counts = resign.verified(self.live)
        self.assertEqual(counts["claude"], 0)
        self.assertEqual(counts["codex"], len(probe_sweep.plan("codex")))
        self.assertEqual(counts["gemini"], len(probe_sweep.plan("gemini")) - len(self.failures))
        self.assertEqual(counts["grok"], len(probe_sweep.plan("grok")))

    def test_all_unfinished_vendors_install_no_verified_old_engine_mappings(self):
        original = self.engine_changed_overlay()
        self.live.write_text(json.dumps(original))
        sweep = self.sweep

        def fail_every_vendor(vendor, root, **kwargs):
            result = sweep(vendor, root, **kwargs)
            result.update(outcome="failed", detail="fixture: sweep failed", passed=[], failed=[])
            return result

        self.sweep = fail_every_vendor
        with patch.object(resign, "install_pending", wraps=resign.install_pending) as install:
            self.assertEqual(self.run_case(all_vendors=True), resign.EXIT_OPERATOR, self.lines)
        self.assertTrue(install.called, "all-failed fixture must cover install_pending")
        expected = {m["config_id"] for m in original["mappings"]}
        self.assertEqual(set(install.call_args.kwargs["invalidated"]), expected)
        self.assertEqual(resign.verified(self.live), {vendor: 0 for vendor in resign.VENDORS})

    def test_vendors_can_be_resigned_one_at_a_time_after_being_held(self):
        self.failures = {}
        self.live.write_text(json.dumps(self.engine_changed_overlay()))
        completed = set()
        for vendor in resign.VENDORS:
            before = len(self.calls)
            result = self.run_case("--vendor", vendor, all_vendors=True)
            completed.add(vendor)
            self.assertCountEqual(self.calls[before:],
                                  [item["config_id"] for item in probe_sweep.plan(vendor)])
            expected = {name: (len(probe_sweep.plan(name)) if name in completed else 0)
                        for name in resign.VENDORS}
            self.assertEqual(resign.verified(self.live), expected, (vendor, result, self.lines))

        self.assertEqual(self.run_case("--check", all_vendors=True), resign.EXIT_OK, self.lines)
        self.assertFalse(any(entry.get("engine_reprobe_count")
                             for entry in self.summary["vendors"].values()))

    def test_vendor_sequence_keeps_preexisting_conclusive_failures_unverified(self):
        failures = {
            "claude": set(),
            "codex": {"codex/gpt-6-1-terra-low"},
            "gemini": {"gemini/gemini-pro-orchestrator-g1-pro"},
            "grok": {"grok/grok-4-7-low", "grok/grok-4-7-high"},
        }
        self.failures = {cid: "missing-token" for ids in failures.values() for cid in ids}
        for vendor, ids in failures.items():
            for entry in probe_sweep.plan(vendor):
                if entry["config_id"] in ids:
                    self.descriptor(self.sweep_root, entry["name"], "fail")
        self.build(self.sweep_root)
        self.live.write_bytes((self.sweep_root / "transport-contracts.local.json").read_bytes())
        original = self.engine_changed_overlay()
        self.assertEqual(set(selector_recheck.deterministic_rows(original)), set(self.failures))
        self.live.write_text(json.dumps(original))

        expected = dict.fromkeys(resign.VENDORS, 0)
        for vendor in ("grok", "claude", "codex", "gemini"):
            with self.subTest(vendor=vendor):
                self.assertEqual(self.run_case("--vendor", vendor, all_vendors=True),
                                 resign.EXIT_OK, self.lines)
                self.assertTrue(self.summary["installed"])
                expected[vendor] = len(probe_sweep.plan(vendor)) - len(failures[vendor])
                self.assertEqual(resign.verified(self.live), expected)
                self.assertEqual(set(selector_recheck.deterministic_rows(self.overlay(), vendor)),
                                 failures[vendor])
        self.assertEqual(self.run_case("--check", all_vendors=True), resign.EXIT_OK, self.lines)
        self.assertEqual(set(selector_recheck.deterministic_rows(self.overlay())), set(self.failures))

    def test_probe_engine_change_reprobes_previous_approved_snapshot(self):
        old = self.overlay()
        old["schema_version"] = 1
        old["snapshot_id"] = "aa-v4.3.2-2026-10-28-v1"
        source = transport_compat.archive()[0]["snapshots"][old["snapshot_id"]]
        rows = {r["id"]: r for r in source["rows"]}
        fields = {"config_id", "identity", "verification", "runtime_effort", "runtime_model",
                  "selector_type", "cli_flag", "evidence_tier"}
        old["mappings"] = [{k: v for k, v in m.items() if k in fields}
                           for m in old["mappings"] if m["identity"]["vendor"] == "gemini"
                           and m["config_id"] in rows]  # Carbon and Hydrogen are absent from that snapshot.
        for mapping in old["mappings"]:
            mapping["identity"] = aa_policy._row_identity(rows[mapping["config_id"]])
        old["unproven"] = []
        old["evidence"] = [e for e in old["evidence"] if e.get("vendor") in (None, "gemini")]
        manifest = self.sweep_root / "probe-manifest.json"
        data = json.loads(manifest.read_text())
        data["probe_runs"] = {cid: files for cid, files in data["probe_runs"].items()
                              if cid.startswith("gemini/") and cid in rows}
        manifest.write_text(json.dumps(data))
        next(e for e in old["evidence"] if not e.get("vendor"))["sha256"] = resign.sha256(manifest)
        self.live.write_text(json.dumps(old))
        self.assertNotEqual(source["engine"], transport_compat.engine_contract())
        self.assertEqual(resign.verified(self.live)["gemini"], 0)
        self.update("gemini")
        self.assertEqual(self.run_case(), 60, self.lines)
        self.assertCountEqual(self.calls, [entry["config_id"] for entry in self.entries])
        self.assertEqual(resign.verified(self.live)["gemini"], 14)
        self.assertEqual(len(self.pending()), 6)
        self.assertEqual(self.overlay()["snapshot_id"], build_overlay.REGISTRY["snapshot"]["id"])

    def test_four_pass_six_pending_install_current_pin_and_retry_without_cooldown(self):
        old = self.overlay()
        self.update("gemini")
        self.assertEqual(self.run_case(all_vendors=True), 60, self.lines)
        overlay = self.overlay()
        self.assertEqual(resign.verified(self.live)["gemini"], 14)
        self.assertEqual(set(self.pending()), set(self.failures))
        self.assertEqual(overlay["snapshot_id"], build_overlay.REGISTRY["snapshot"]["id"])
        for cid, item in self.pending().items():
            original = next(m for m in old["mappings"] if m["config_id"] == cid)
            self.assertEqual(item["pending_recheck"]["mapping"], original)
            self.assertEqual(item["pending_recheck"]["consecutive_runs"], 1)
        self.assertEqual(self.summary["partially_re_signed"]["gemini"]["pending_count"], 6)
        self.failures.clear()
        self.calls.clear()
        self.assertEqual(self.run_case(), 0, self.lines)
        self.assertEqual(set(self.calls), set(m["config_id"] for m in old["mappings"]
                                             if m["identity"]["vendor"] == "gemini" and "claude" in m["runtime_model"]))
        self.assertEqual(resign.verified(self.live)["gemini"], 20)
        self.assertEqual(self.pending(), {})

    def test_non_environment_failure_holds_vendor_and_preserves_original_proofs(self):
        cid = next(iter(self.failures))
        self.failures[cid] = "wrong-model"
        old = self.overlay()
        self.update("gemini")
        self.assertEqual(self.run_case(), 20, self.lines)
        self.assertEqual(self.summary["re_signed"], [])
        self.assertEqual([e for e in self.overlay()["evidence"] if e.get("vendor") == "gemini"],
                         [e for e in old["evidence"] if e.get("vendor") == "gemini"])
        self.assertEqual(self.smoke_calls, [])

    def test_tier_regression_holds_vendor_even_if_probe_passed(self):
        self.failures = {self.entries[0]["config_id"]: "weak-proof"}
        self.update("gemini")
        self.assertEqual(self.run_case(), 20, self.lines)
        self.assertIn("evidence-tier-regression", "\n".join(self.lines))

    def test_origin_changes_never_probe_or_install_new_proof(self):
        for signer in ("OTHERTEAM1", "unsigned", "invalid", "unverifiable"):
            with self.subTest(signer=signer):
                old = self.overlay()
                self.update("gemini")
                self.signers["gemini"] = signer
                self.assertEqual(self.run_case(), 20, self.lines)
                self.assertEqual(self.calls, [])
                self.assertEqual(self.summary["re_signed"], [])
                self.assertEqual(self.overlay()["evidence"], old["evidence"])

    def test_allow_shrink_removes_retained_selectors(self):
        self.update("gemini")
        self.assertEqual(self.run_case(), 60, self.lines)
        self.assertEqual(self.run_case("--allow-shrink"), 20, self.lines)
        self.assertEqual(self.pending(), {})
        self.assertEqual(resign.verified(self.live)["gemini"], 14)

    def test_partial_check_doctor_and_refusal_name_selector_and_reason(self):
        for path in self.bins.values():
            path.write_text('#!/bin/sh\n[ "$1" = "--version" ] && echo fixture && exit 0\nexit 97\n')
            path.chmod(0o755)
        self.assertEqual(self.run_case(), 60, self.lines)
        for entry in self.entries:
            result = self.decision(entry)
            self.assertEqual(result["allowed"], entry["config_id"] not in self.failures, result)
            if not result["allowed"]:
                self.assertEqual(result["code"], "selector-pending-recheck")
                self.assertIn(entry["config_id"], result["message"])
                self.assertIn("quota", result["message"])
                self.assertIn("Resets in 37h16m12s", result["message"])
        self.assertEqual(self.run_case("--check"), 60, self.lines)
        entry = self.summary["vendors"]["gemini"]
        self.assertFalse(entry["stale"])
        self.assertEqual(entry["pending_count"], 6)
        self.doctor_env = self.cli_environment()
        result = self.doctor("omnilane doctor", "--json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("6 selector(s) pending", result.stdout)
        self.assertNotIn("stale vendor(s) gemini", result.stdout)
        for cid in self.failures:
            self.assertIn(cid, result.stdout)

    def test_daily_keeps_exact_partial_counts_and_clears_after_recovery(self):
        self.update("gemini")
        self.assertEqual(self.run_case("--daily"), 60, self.lines)
        state = verification_status.load()["pending"]["gemini"]
        self.assertEqual(state["reason"], "partially-re-signed")
        self.assertEqual(set(state["config_ids"]), set(self.failures))
        self.assertEqual(state["pending_count"], 6)
        self.assertEqual(self.run_case("--daily", "--check"), 60, self.lines)
        self.assertEqual(verification_status.load()["pending"]["gemini"]["pending_count"], 6)
        self.failures.clear()
        self.assertEqual(self.run_case("--daily", now=datetime.now(timezone.utc) + timedelta(hours=38)), 0, self.lines)
        self.assertNotIn("gemini", verification_status.load()["pending"])

    def test_partial_smoke_failure_rolls_back_exact_overlay(self):
        old = self.live.read_bytes()
        self.update("gemini")
        self.assertEqual(self.run_case(smoke=(False, "fixture failure")), 30, self.lines)
        self.assertEqual(self.live.read_bytes(), old)

    def test_smoke_chooses_a_verified_selector(self):
        self.update("gemini")
        self.assertEqual(self.run_case(), 60, self.lines)
        called = []
        def runner(argv, **kwargs):
            called.append(argv)
            return existing.SimpleNamespace(returncode=1, stdout="", stderr="fixture stop")
        ok, _ = resign.smoke("gemini", self.overlay(), self.live, runner=runner)
        self.assertFalse(ok)
        model = called[0][called[0].index("--model") + 1]
        selected = next(e for e in self.entries if e["model"] == model)
        self.assertNotIn(selected["config_id"], self.pending())
        self.assertTrue(self.decision(selected)["allowed"])

    def test_later_cli_drift_does_not_hide_pending_reason_or_allow_other_rows(self):
        self.update("gemini")
        self.assertEqual(self.run_case(), 60, self.lines)
        self.update("gemini", version="1.2.0")
        for entry in self.entries:
            result = self.decision(entry)
            self.assertFalse(result["allowed"])
            if entry["config_id"] in self.failures:
                self.assertEqual(result["code"], "selector-pending-recheck")
                self.assertIn("quota", result["message"])

    def test_dispatch_dry_run_allows_verified_and_names_pending_reason(self):
        for path in self.bins.values():
            path.write_text('#!/bin/sh\n[ "$1" = "--version" ] && echo fixture && exit 0\nexit 97\n')
            path.chmod(0o755)
        self.assertEqual(self.run_case(), 60, self.lines)
        registry = build_overlay.REGISTRY
        row = max(registry["scored_configs"], key=lambda r: r["score"])
        caller = self.base / "caller.json"
        caller.write_text(json.dumps(dict(schema_version=1, kind="model", snapshot_id=registry["snapshot"]["id"],
                                          caller=aa_policy._row_identity(row), inherited_ceiling=row["score"])))
        for pending in (False, True):
            entry = next(e for e in self.entries if (e["config_id"] in self.failures) == pending)
            result = subprocess.run(["/bin/bash", str(ROOT / "bin/omnilane"), "route", "--dry-run",
                                     "--caller-context", str(caller), "--vendor", "gemini", "--model",
                                     entry["model"], "consult", "offline selector test"],
                                    env=self.cli_environment(), text=True, capture_output=True, timeout=30)
            output = result.stdout + result.stderr
            if "ps" in output and "sandbox" in output:
                self.skipTest(output.strip())
            if pending:
                self.assertNotEqual(result.returncode, 0, output)
                for value in ("selector-pending-recheck", entry["config_id"], "quota", "Resets in 37h16m12s"):
                    self.assertIn(value, output)
            else:
                self.assertEqual(result.returncode, 0, output)
                self.assertIn("dry_run=yes", result.stdout)

    def test_repeated_partial_run_keeps_all_selectors_and_advances_counters(self):
        self.update("gemini")
        self.assertEqual(self.run_case(), 60, self.lines)
        self.calls.clear()
        self.assertEqual(self.run_case(), 60, self.lines)
        self.assertEqual(set(self.calls), set(self.failures))
        self.assertEqual(resign.verified(self.live)["gemini"], 14)
        self.assertTrue(all(u["pending_recheck"]["consecutive_runs"] == 2 for u in self.pending().values()))

    def test_all_environment_failures_remain_pending_but_are_not_partial_success(self):
        self.failures = {e["config_id"]: "quota" for e in self.entries}
        self.update("gemini")
        self.assertEqual(self.run_case("--daily"), 20, self.lines)
        self.assertEqual(self.summary["re_signed"], [])
        self.assertNotIn("gemini", self.summary.get("partially_re_signed", {}))
        self.assertEqual(len(self.pending()), 20)
        self.assertEqual(resign.verified(self.live)["gemini"], 0)
        self.assertEqual(self.smoke_calls, [])
        self.assertEqual(verification_status.load()["pending"]["gemini"]["pending_count"], 20)
        self.assertEqual(self.run_case("--check"), 10, self.lines)
        self.failures.clear()
        self.calls.clear()
        self.assertEqual(self.run_case(), 0, self.lines)
        self.assertEqual(len(self.calls), 20)
        self.assertEqual(resign.verified(self.live)["gemini"], 20)

    def test_corrupted_pending_proof_is_reported_and_cannot_dispatch(self):
        self.update("gemini")
        self.assertEqual(self.run_case(), 60, self.lines)
        pending = next(e for e in self.entries if e["config_id"] in self.pending())
        root = resign.previous_root(self.overlay())
        evidence = root / "evidence" / f"{pending['name']}.stderr"
        evidence.write_text(evidence.read_text() + " changed")
        before = self.live.read_bytes()
        self.calls.clear()
        # It was already pending; intact siblings keep the existing partial
        # status, while damaged failure evidence adds a row-local diagnosis.
        self.assertEqual(self.run_case("--check"), 60, self.lines)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.live.read_bytes(), before)
        self.assertFalse(self.decision(pending)['allowed'])
        self.assertEqual(resign.verified(self.live)['gemini'], 14)
        self.assertEqual(self.summary['vendors']['gemini']['invalidated_evidence'],
                         [pending['config_id']])
        self.assertIn('1 row(s) invalidated', '\n'.join(self.lines))
        self.assertIn('omnilane resign --vendor gemini', '\n'.join(self.lines))


class SelectorFixTests(SelectorFixture, unittest.TestCase):
    def test_pending_becomes_deterministic_without_holding_recovered_siblings(self):
        self.update("gemini")
        self.assertEqual(self.run_case("--daily"), 60, self.lines)
        cid = next(iter(self.failures))
        self.failures = {cid: "wrong-model"}
        self.calls.clear()
        self.assertEqual(self.run_case(), 0, self.lines)  # An interactive retry refreshes saved daily status too.
        self.assertEqual(len(self.calls), 6)
        self.assertEqual(self.summary["held"], [])
        self.assertEqual(resign.verified(self.live)["gemini"], 19)
        self.assertEqual(self.pending(), {})
        row = next(u for u in self.overlay()["unproven"] if u["config_id"] == cid)
        self.assertEqual(row["verdict_reason"], "client-record-mismatch")
        decision = self.decision(next(e for e in self.entries if e["config_id"] == cid))
        self.assertFalse(decision["allowed"])
        self.assertIn("client-record-mismatch", decision["message"])
        self.assertNotIn("quota", decision["message"])
        self.assertIn("client-record-mismatch", verification_status.pending_summary())
        self.assertEqual(verification_status.load()["pending"]["gemini"]["config_ids"], [cid])
        self.doctor_env = self.cli_environment()
        doctor = self.doctor("omnilane doctor", "--json")
        self.assertIn("client-record-mismatch", doctor.stdout)
        self.calls.clear()
        self.assertEqual(self.run_case("--daily", interactive=False), 0, self.lines)
        self.assertEqual(self.calls, [])
        self.assertIn("client-record-mismatch", verification_status.pending_summary())

    def test_pending_tier_regression_is_unproven_without_holding_vendor(self):
        self.update("gemini")
        self.assertEqual(self.run_case(), 60, self.lines)
        cid = next(iter(self.failures))
        self.failures = {cid: "weak-proof"}
        self.assertEqual(self.run_case(), 0, self.lines)
        self.assertEqual(self.summary["held"], [])
        self.assertEqual(resign.verified(self.live)["gemini"], 19)
        self.assertEqual(self.pending(), {})
        self.assertFalse(self.decision(next(e for e in self.entries if e["config_id"] == cid))["allowed"])

    def test_unattended_third_pending_run_cools_down_and_interactive_always_retries(self):
        with patch(__name__ + ".QUOTA", "quota exhausted"):
            self.update("gemini")
            self.assertEqual(self.run_case(interactive=False), 60, self.lines)
            self.assertEqual(len(self.calls), 20)
            self.calls.clear()
            self.assertEqual(self.run_case(interactive=False), 60, self.lines)
            self.assertEqual(len(self.calls), 6)
            self.calls.clear()
            self.assertEqual(self.run_case(interactive=False), 60, self.lines)
            self.assertEqual(self.calls, [])
            self.assertEqual(self.run_case("--retry-failed", interactive=False), 60, self.lines)
            self.assertEqual(self.calls, [])
            self.assertTrue(all(u["pending_recheck"]["consecutive_runs"] == 2 for u in self.pending().values()))
            with patch.object(probe_failure, "datetime", wraps=datetime) as clock:
                clock.now.return_value = datetime.now(timezone.utc) + timedelta(hours=21)
                self.assertEqual(self.run_case("--daily", interactive=False), 60, self.lines)
            self.assertEqual(len(self.calls), 6)
            self.assertTrue(all(u["pending_recheck"]["consecutive_runs"] == 3 for u in self.pending().values()))
            self.calls.clear()
            self.assertEqual(self.run_case(interactive=True), 60, self.lines)
            self.assertEqual(len(self.calls), 6)

    def test_reset_hint_blocks_unattended_but_not_interactive(self):
        self.update("gemini")
        self.assertEqual(self.run_case(interactive=False), 60, self.lines)
        self.calls.clear()
        before = {cid: row["pending_recheck"] for cid, row in self.pending().items()}
        self.assertEqual(self.run_case("--daily", interactive=True), 60, self.lines)
        self.assertEqual(self.calls, [])  # --daily remains unattended even with a tty.
        self.assertEqual(self.run_case("--daily", "--retry-failed", interactive=True), 60, self.lines)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.run_case("--retry-failed", interactive=False), 60, self.lines)
        self.assertEqual(self.calls, [])
        self.assertEqual({cid: row["pending_recheck"] for cid, row in self.pending().items()}, before)
        with patch.object(probe_failure, "datetime", wraps=datetime) as clock:
            clock.now.return_value = datetime.now(timezone.utc) + timedelta(hours=38)
            self.assertEqual(self.run_case(interactive=False), 60, self.lines)
        self.assertEqual(len(self.calls), 6)
        self.calls.clear()
        self.assertEqual(self.run_case(interactive=True), 60, self.lines)
        self.assertEqual(len(self.calls), 6)

    def test_allow_shrink_restores_ordinary_failure_cooldown(self):
        self.update("gemini")
        self.assertEqual(self.run_case(), 60, self.lines)
        self.assertEqual(self.run_case("--allow-shrink"), 20, self.lines)
        self.assertEqual(self.pending(), {})
        failures = probe_failure.failed_probes(self.overlay(), "gemini")
        self.assertEqual(set(failures), set(self.failures))
        self.assertTrue(all(probe_failure.cooldown(f["last_failed_at"])[0] for f in failures.values()))
        self.calls.clear()
        self.assertEqual(self.run_case(interactive=False), 20, self.lines)
        self.assertEqual(self.calls, [])
        for entry in self.entries:
            if entry["config_id"] in self.failures:
                self.assertNotEqual(self.decision(entry)["code"], "selector-pending-recheck")

    def test_skipped_pending_keeps_its_timestamp_and_counter_when_siblings_recover(self):
        with patch(__name__ + ".QUOTA", "quota exhausted"):
            self.update("gemini")
            self.assertEqual(self.run_case(), 60, self.lines)
            changed = self.overlay()
            item = next(u for u in changed["unproven"] if u.get("pending_recheck"))
            item["pending_recheck"]["consecutive_runs"] = 2
            cid = item["config_id"]
            before = copy.deepcopy(item)
            self.live.write_text(json.dumps(changed))
            self.failures.clear()
            self.calls.clear()
            self.assertEqual(self.run_case(interactive=False), 60, self.lines)
            self.assertEqual(len(self.calls), 5)
            self.assertNotIn(cid, self.calls)
            self.assertEqual(self.pending(), {cid: before})
            self.assertEqual(resign.verified(self.live)["gemini"], 19)

    def test_unattended_allow_shrink_drops_pending_without_bypassing_reset(self):
        self.update("gemini")
        self.assertEqual(self.run_case(), 60, self.lines)
        self.calls.clear()
        self.assertEqual(self.run_case("--allow-shrink", interactive=False), 20, self.lines)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.pending(), {})
        self.assertTrue(all(probe_failure.cooldown(row["last_failed_at"])[0]
                            for row in probe_failure.failed_probes(self.overlay(), "gemini").values()))

    def test_daily_unprobed_gap_takes_priority_over_partial_success(self):
        self.update("gemini")
        original = resign.unprobed
        gap = probe_sweep.plan("grok")[0]["config_id"]
        def unprobed(overlay, vendor):
            return [gap] if vendor == "grok" else original(overlay, vendor)
        with patch.object(resign, "unprobed", side_effect=unprobed):
            self.assertEqual(self.run_case("--daily"), 20, self.lines)
        state = verification_status.load()["pending"]
        self.assertIn(gap, state["grok"]["config_ids"])
        self.assertEqual(state["gemini"]["pending_count"], 6)
        verification_status.record(60, summary={"partially_re_signed": {"gemini":
            {"verified_count": 14, "pending_count": 6, "config_ids": sorted(self.failures)}},
            "still_unprobed": {"grok": [gap]}})
        self.assertIn(gap, verification_status.load()["pending"]["grok"]["config_ids"])
        before = copy.deepcopy(verification_status.load()["pending"]["grok"])
        verification_status.record(60, summary={"partially_re_signed": {"gemini":
            {"verified_count": 14, "pending_count": 6, "config_ids": sorted(self.failures)}}})
        self.assertEqual(verification_status.load()["pending"]["grok"], before)

    def test_check_does_not_mask_non_pending_conditions(self):
        self.update("gemini")
        self.assertEqual(self.run_case(), 60, self.lines)
        current = self.live.read_bytes()
        cid = next(iter(self.pending()))
        # Drop retention, keeping valid negative evidence: an ordinary environment failure.
        changed = self.overlay()
        next(u for u in changed["unproven"] if u["config_id"] == cid).pop("pending_recheck")
        self.live.write_text(json.dumps(changed))
        self.assertEqual(self.run_case("--check"), 10, self.lines)
        self.assertEqual(self.run_case(interactive=False), 20, self.lines)
        self.live.write_bytes(current)
        changed = self.overlay()
        mapping = next(m for m in changed["mappings"] if m["identity"]["vendor"] == "gemini")
        mapping["pending_recheck"] = {"reason": "regressed", "consecutive_runs": 1}
        self.live.write_text(json.dumps(changed))
        self.assertEqual(self.run_case("--check"), 10, self.lines)
        self.assertEqual(self.run_case(interactive=False), 20, self.lines)
        self.live.write_bytes(current)
        original = resign.detect
        for condition in ("expired", "unprobed"):
            def detect(overlay, anchors):
                report = original(overlay, anchors)
                report["gemini"][condition] = [cid]
                return report
            with self.subTest(condition=condition), patch.object(resign, "detect", side_effect=detect):
                self.assertEqual(self.run_case("--check"), 10, self.lines)

    def test_daily_partial_message_reports_counts_not_total_failure(self):
        self.update("gemini")
        self.assertEqual(self.run_case("--daily"), 60, self.lines)
        text = "\n".join(self.lines)
        self.assertNotIn("automatic verification did not complete", text)
        self.assertIn("14 verified", text)
        self.assertIn("6", text)
        self.assertIn("omnilane resign", text)

    def test_check_counts_cannot_prove_failures_are_retained(self):
        self.update("gemini")
        self.assertEqual(self.run_case(), 60, self.lines)
        original = resign.detect
        for field in ("failed_environment", "pending_selectors"):
            for value in (1, True):
                def detect(overlay, anchors):
                    report = original(overlay, anchors)
                    report["gemini"][field] = value
                    return report
                with self.subTest(field=field, value=value), patch.object(resign, "detect", side_effect=detect):
                    self.assertEqual(self.run_case("--check"), 10, self.lines)

    def test_daily_partial_does_not_mark_healthy_vendors_or_recovered_rows_pending(self):
        self.update("gemini")
        self.assertEqual(self.run_case("--daily", all_vendors=True), 60, self.lines)
        self.assertEqual(set(verification_status.load()["pending"]), {"gemini"})
        cid = next(iter(self.failures))
        self.failures = {cid: "quota"}
        self.assertEqual(self.run_case("--daily", all_vendors=True,
                                       now=datetime.now(timezone.utc) + timedelta(hours=38)), 60, self.lines)
        state = verification_status.load()["pending"]
        self.assertEqual(set(state), {"gemini"})
        self.assertEqual(state["gemini"]["config_ids"], [cid])
        self.assertEqual(state["gemini"]["pending_config_ids"], [cid])
        self.assertEqual(state["gemini"]["pending_count"], 1)

    def test_check_and_real_run_keep_expired_and_unprobed_conditions_distinct(self):
        self.update("gemini")
        self.assertEqual(self.run_case(), 60, self.lines)
        baseline = self.live.read_bytes()
        entry = next(e for e in self.entries if e["config_id"] not in self.failures)
        cid = entry["config_id"]
        self.failures[cid] = "quota"
        for condition in ("expired", "unprobed"):
            with self.subTest(condition=condition):
                self.live.write_bytes(baseline)
                overlay = self.overlay()
                if condition == "expired":
                    next(m for m in overlay["mappings"] if m["config_id"] == cid)["expires_at"] = "2000-01-01T00:00:00+00:00"
                else:
                    root = resign.previous_root(overlay)
                    path = root / "evidence" / (entry["name"] + ".json")
                    path.rename(path.with_suffix(".not-probed"))
                    prior = self.pending()
                    self.build(root)
                    overlay = json.loads((root / "transport-contracts.local.json").read_text())
                    for item in overlay["unproven"]:
                        if item["config_id"] in prior:
                            item["pending_recheck"] = prior[item["config_id"]]["pending_recheck"]
                self.live.write_text(json.dumps(overlay))
                self.calls.clear()
                self.assertEqual(self.run_case("--check"), 10, self.lines)
                self.assertEqual(self.calls, [])
                self.assertEqual(self.run_case(interactive=False), 20, self.lines)
                self.assertEqual(self.calls, [cid])
                self.assertNotIn(cid, self.pending())

    def test_refusal_reason_redacts_sensitive_fields_and_preserves_reset(self):
        for reason in probe_failure.CONCLUSIVE_REASONS:
            self.assertEqual(probe_failure.public_reason(reason), reason)
        raw = ("quota-exhausted: person@example.com account_id=account-secret organization id: tenant-secret "
               "Bearer abcdefghijklmnopqrstuvwxyz123456 token=secret-token-value\n"
               "detail " * 35 + "Resets in 37h16m12s")
        safe = probe_failure.public_reason(raw)
        self.assertLessEqual(len(safe), 160)
        self.assertEqual(safe, " ".join(safe.split()))
        self.assertIn("Resets in 37h16m12s", safe)
        for secret in ("person@example.com", "account-secret", "tenant-secret", "abcdefghijklmnopqrstuvwxyz123456", "secret-token-value"):
            self.assertNotIn(secret, safe)
        for text, secret in [('"account_id": "acc123"', "acc123"), ('"token": "short-secret"', "short-secret"),
                             ("organisation id organisation123", "organisation123"), ("account: abc123", "abc123"),
                             ("api_key=key123", "key123"), ("person@localhost", "person@localhost")]:
            with self.subTest(reason=text):
                self.assertNotIn(secret, probe_failure.public_reason(text))
        self.update("gemini")
        self.assertEqual(self.run_case(), 60, self.lines)
        changed = self.overlay()
        for row in changed["unproven"]:
            if row.get("pending_recheck"):
                row["verdict_reason"] = raw
        self.live.write_text(json.dumps(changed))
        entry = next(e for e in self.entries if e["config_id"] in self.failures)
        result = self.decision(entry)
        self.assertEqual(result["pending_recheck"][entry["config_id"]], safe)
        self.assertNotIn("person@example.com", json.dumps(result))
        from overlay_diagnostics import unproven_rows
        diagnostic = next(row for row in unproven_rows(changed, build_overlay.REGISTRY)
                          if row["config_id"] == entry["config_id"])
        self.assertEqual(diagnostic["reason"], safe)
        self.assertEqual(next(u for u in self.overlay()["unproven"] if u["config_id"] == entry["config_id"])["verdict_reason"], raw)


class SelectorSummaryShapeTests(StatusHome):
    def test_sweep_counts_fail_closed_without_row_evidence(self):
        for key in ("passed", "failed"):
            for value in (1, True):
                with self.subTest(key=key, value=value):
                    result = {"passed": [], "failed": [], key: value}
                    with self.assertRaisesRegex(ValueError, "requires config IDs"):
                        selector_recheck.regressions(self.home, {}, "codex", result)

    def test_scalar_conditions_preserve_vendor_without_inventing_rows(self):
        for key in ("still_failed_environment", "deferred_retries", "failed_retries",
                    "still_unprobed", "deterministic_failures", "selector_pending",
                    "partially_re_signed", "pending_recheck"):
            for value in (1, True, 2.5, "legacy condition"):
                with self.subTest(key=key, value=value):
                    verification_status.record(20, ["codex"], {"held": {"grok": True}, key: {"codex": value}})
                    entry = self.pending()["codex"]
                    self.assertEqual(entry["config_ids"], [])
                    self.assertIn("codex", verification_status.pending_summary())
                    verification_status.record(0, ["codex"])

    def test_container_conditions_keep_only_registry_rows(self):
        cid = next(cid for cid in build_overlay.ROWS if cid.startswith("codex/"))
        for key in ("still_failed_environment", "deferred_retries", "failed_retries",
                    "still_unprobed", "deterministic_failures", "selector_pending",
                    "partially_re_signed", "pending_recheck"):
            for value in ([cid, "unknown"], (cid, "unknown"), {cid, "unknown"},
                          {cid: "model-mismatch", "unknown": "private"},
                          UserDict({cid: "model-mismatch"})):
                with self.subTest(key=key, value=value):
                    verification_status.record(20, ["codex"], {"held": {"grok": True}, key: {"codex": value}})
                    self.assertEqual(self.pending()["codex"]["config_ids"], [cid])
                    if key == "deterministic_failures" and isinstance(value, (dict, UserDict)):
                        self.assertEqual(self.pending()["codex"][key], {cid: "model-mismatch"})
                    verification_status.record(0, ["codex"])

    def test_nested_pending_and_report_counts_are_not_iterated(self):
        for key in ("selector_pending", "partially_re_signed"):
            verification_status.record(60, ["codex"], {key: {"codex": {
                "config_ids": 2, "pending_count": 2, "verified_count": 4}}})
            entry = self.pending()["codex"]
            self.assertEqual(entry["config_ids"], [])
            self.assertEqual((entry["pending_count"], entry["verified_count"]), (2, 4))
        verification_status.record(10, ["codex"], {"vendors": {"codex": {
            "unprobed": 1, "failed_environment": True, "pending_selectors": 2}}})
        self.assertEqual(self.pending()["codex"]["config_ids"], [])

    def test_partial_summary_counts_accept_legacy_shapes(self):
        cid = next(cid for cid in build_overlay.ROWS if cid.startswith("codex/"))
        for value, count in ((2, "2"), (True, "unknown"), ([cid], "1"),
                             ({cid: "quota-exhausted"}, "1"),
                             ({"verified_count": 4, "pending_count": 2, "config_ids": 2}, "2")):
            with self.subTest(value=value):
                lines = []
                code = verification_status.run_daily(lambda: 60, ["codex"],
                    {"partially_re_signed": {"codex": value}}, log=lines.append)
                self.assertEqual(code, 60)
                self.assertIn(count + " pending", "\n".join(lines))
                self.assertIn("codex", self.pending())

    def test_partial_other_vendor_does_not_clear_scalar_conditions(self):
        for key in ("still_failed_environment", "deferred_retries", "failed_retries",
                    "still_unprobed", "deterministic_failures", "pending_recheck"):
            with self.subTest(key=key):
                verification_status.record(60, summary={"partially_re_signed": {"gemini": 1},
                    "vendors": {"codex": {"drifted": False}}, key: {"codex": 1}})
                self.assertIn("codex", self.pending())


class SelectorClassificationTests(SelectorFixture, unittest.TestCase):
    def test_wrong_model_record_beats_stderr_noise_for_all_three_vendors(self):
        for vendor in ("gemini", "grok", "codex"):
            for exit_code in (0, 1):
                with self.subTest(vendor=vendor, exit_code=exit_code):
                    entry = probe_sweep.plan(vendor)[0]
                    path = self.sweep_root / "evidence" / (entry["name"] + ".json")
                    self.descriptor(self.sweep_root, entry["name"], "pass")
                    descriptor = json.loads(path.read_text())
                    descriptor["exit_code"] = exit_code
                    stderr = "warning: MCP server unauthorized 401; update check timed out"
                    stdout = json.dumps({"result": probe_sweep.TOKENS[vendor], "modelUsage": {"wrong-model": {}}})
                    suffix = "cli_log" if vendor == "gemini" else "rollout"
                    extra = {suffix: "model\twrong-model\n"} if vendor != "grok" else {}
                    verdict = probe.verdict(descriptor, stdout, stderr, "agy" if vendor == "gemini" else vendor,
                                            probe_sweep.TOKENS[vendor], extra)
                    descriptor.update(zip(("verdict", "verdict_reason", "observed_model", "evidence_tier"), verdict))
                    path.write_text(json.dumps(descriptor))
                    path.with_suffix(".stdout").write_text(stdout)
                    path.with_suffix(".stderr").write_text(stderr)
                    for key, value in extra.items():
                        path.with_suffix("." + key).write_text(value)
                    outcome = dict(passed=[], failed=[entry["config_id"]])
                    environment, conclusive = selector_recheck.regressions(self.sweep_root, self.overlay(), vendor, outcome)
                    self.assertEqual(environment, {})
                    self.assertIn(entry["config_id"], conclusive)
                    self.assertIn("mismatch", conclusive[entry["config_id"]])

    def test_codex_mcp_401_cannot_mask_account_mismatch_or_ambiguous_exit(self):
        entry = probe_sweep.plan("codex")[0]
        for event in ("model is not supported with this account", None):
            with self.subTest(event=event):
                path = self.sweep_root / "evidence" / (entry["name"] + ".json")
                self.descriptor(self.sweep_root, entry["name"], "pass")
                descriptor = json.loads(path.read_text())
                descriptor["exit_code"] = 1
                stdout = json.dumps({"type": "turn.failed", "error": {"message": event}}) if event else ""
                stderr = "ERROR MCP server failed with 401 Unauthorized"
                path.with_suffix(".rollout").write_text("")
                verdict = probe.verdict(descriptor, stdout, stderr, "codex", probe_sweep.TOKENS["codex"])
                descriptor.update(zip(("verdict", "verdict_reason", "observed_model", "evidence_tier"), verdict))
                path.write_text(json.dumps(descriptor))
                path.with_suffix(".stdout").write_text(stdout)
                path.with_suffix(".stderr").write_text(stderr)
                environment, conclusive = selector_recheck.regressions(self.sweep_root, self.overlay(), "codex",
                                                                       dict(passed=[], failed=[entry["config_id"]]))
                self.assertEqual(environment, {})
                self.assertIn(entry["config_id"], conclusive)


class SelectorLoginTests(retry_fixture.RetryFixture, unittest.TestCase):
    def test_timeout_is_not_evidence_that_a_selector_authenticated(self):
        entries = probe_sweep.plan("claude")
        self.update("claude")
        self.behavior = {entries[0]["config_id"]: "timeout", entries[1]["config_id"]: "plain-login"}
        self.assertEqual(self.run_retry(), 20, self.lines)
        self.assertEqual(self.calls, [entry["config_id"] for entry in entries[:2]])
        self.assertEqual(self.args.status_summary["re_signed"], [])
        self.assertEqual(self.args.status_summary["sweeps"]["claude"]["outcome"], "unprobeable")

    def test_login_stop_does_not_increment_unattempted_pending_rows(self):
        entries = probe_sweep.plan("claude")[-2:]
        self.update("claude")
        self.behavior = {entry["config_id"]: "quota" for entry in entries}
        self.assertEqual(self.run_retry(), 60, self.lines)
        self.behavior = {entry["config_id"]: "plain-login" for entry in entries}
        self.calls.clear()
        self.assertEqual(self.run_retry(), 60, self.lines)
        self.assertEqual(self.calls, [entries[0]["config_id"]])
        self.assertEqual(self.failure(entries[0])["pending_recheck"]["consecutive_runs"], 2)
        self.assertEqual(self.failure(entries[1])["pending_recheck"]["consecutive_runs"], 1)
        self.calls.clear()
        self.assertEqual(self.run_retry(), 60, self.lines)
        self.assertEqual(self.calls, [entries[1]["config_id"]])

    def test_first_login_failure_with_transient_noise_still_calls_once(self):
        entries = probe_sweep.plan("claude")
        self.update("claude")
        self.behavior = {entry["config_id"]: "plain-login" for entry in entries}
        def noisy(root, entry, record):
            (root / "evidence" / (entry["name"] + ".stderr")).write_text("not logged in; warning: update check timed out")
        self.hook = noisy
        self.assertEqual(self.run_retry(interactive=True), 20, self.lines)
        self.assertEqual(self.calls, [entries[0]["config_id"]])
        self.assertEqual(self.args.status_summary["sweeps"]["claude"]["outcome"], "unprobeable")
        self.smoke.assert_not_called()

    def test_complete_environment_failure_uses_pending_records_then_recovers(self):
        entries = probe_sweep.plan("claude")
        self.update("claude")
        self.behavior = {entry["config_id"]: "plain-login" for entry in entries}
        old = self.overlay()
        self.assertEqual(self.run_retry(), 20, self.lines)
        self.assertEqual(self.calls, [entries[0]["config_id"]])
        self.assertEqual(self.overlay()["evidence"], old["evidence"])
        self.assertEqual(self.args.status_summary["re_signed"], [])
        self.assertEqual(resign.verified(self.live)["claude"], len(entries))  # Old pin only.
        self.smoke.assert_not_called()
        self.assertFalse(selector_recheck.pending_rows(self.overlay(), "claude"))
        verification_status.record(20, ["claude"], self.args.status_summary)
        self.assertEqual(verification_status.load()["pending"]["claude"]["reason"], "needs-login-session")
        self.assertIn("log in", "\n".join(self.lines))
        self.behavior.clear()
        self.calls.clear()
        self.assertEqual(self.run_retry(), 0, self.lines)
        self.assertEqual(len(self.calls), len(entries))
        self.assertEqual(resign.verified(self.live)["claude"], len(entries))

    def test_model_login_failure_does_not_abort_other_selectors(self):
        entry = probe_sweep.plan("claude")[-1]
        self.update("claude")
        self.behavior[entry["config_id"]] = "plain-login"
        self.assertEqual(self.run_retry(), 60, self.lines)
        self.assertEqual(len(self.calls), len(probe_sweep.plan("claude")))
        self.assertTrue(self.failure(entry)["pending_recheck"])
        self.assert_unverified(entry)
        for other in probe_sweep.plan("claude")[:-1]:
            self.assertTrue(self.decision(other)["allowed"])


if __name__ == "__main__":
    unittest.main()
