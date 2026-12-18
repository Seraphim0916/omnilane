#!/usr/bin/env python3
"""First-run guidance: wording and ordering only; every gate decision is unchanged.

Offline: fake vendor executables and mocked probes from the resign fixtures.
"""
import offline_env  # Activate suite isolation for direct file execution.
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import test_resign_init as init_fixtures

resign = init_fixtures.resign
import aa_policy
import resign_plan
import verification_status

ROOT = Path(__file__).resolve().parents[1]


class NoOverlayRefusalTests(unittest.TestCase):
    def decide(self, registry):
        caller = next(row for row in registry["scored_configs"] if row["id"] == "codex/gpt-6-3-astra")
        context = {"schema_version": 1, "snapshot_id": registry["snapshot"]["id"], "kind": "model",
                   "caller": {key: caller[key] for key in aa_policy.IDENTITY_FIELDS},
                   "inherited_ceiling": caller["score"]}
        return aa_policy.decide(registry, "fixture-sha", vendor="codex", model="gpt-6.2-sol",
                                effort="high", caller=context, caller_sha256="caller-sha")

    def load(self, overlay):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("OMNILANE_AA_TRANSPORT_OVERLAY", None)
            os.environ.pop("OMNILANE_AA_OVERLAY_SHA256", None)
            if overlay is not None:
                os.environ["OMNILANE_AA_TRANSPORT_OVERLAY"] = overlay
            registry, _ = aa_policy.load_registry(ROOT / "config/aa-model-policy.json")
        return registry

    def test_without_any_overlay_the_refusal_points_at_first_time_setup(self):
        result = self.decide(self.load(None))
        self.assertFalse(result["allowed"])
        self.assertEqual(result["code"], "runtime-mapping-unverified")
        self.assertEqual(result["failed_gate"], "target-transport")
        self.assertEqual(result["next_command"], "omnilane resign --init")
        self.assertIs(result["requires_gui_session"], True)
        self.assertIn("first-time setup", result["message"])
        self.assertIn("omnilane resign --init --vendor VENDOR", result["message"])
        self.assertIn("首次設定", result["message_zh_tw"])

    def test_a_configured_host_keeps_the_per_vendor_next_step(self):
        registry = json.loads((ROOT / "config/aa-model-policy.json").read_text())
        result = self.decide(registry)
        self.assertFalse(result["allowed"])
        self.assertEqual(result["next_command"], "omnilane resign --vendor codex")
        self.assertNotIn("first-time setup", result["message"])


class BudgetLineTests(unittest.TestCase):
    def test_vendor_line_is_english_first_and_keeps_the_chinese_suffix(self):
        entry = resign_plan.request_budget("grok", 6, True)
        line = resign_plan.budget_line("grok", entry)
        self.assertTrue(line.startswith(f"omnilane: grok: {entry['planned_real_requests']} real request(s) planned"),
                        line)
        self.assertIn(f"up to {entry['max_real_requests']} requests including retries", line)
        self.assertIn(f" / 將對 grok 發 {entry['planned_real_requests']} 個真實請求", line)

    def test_total_line_sums_every_selected_vendor(self):
        entries = {v: resign_plan.request_budget(v, n, True) for v, n in (("claude", 3), ("grok", 2))}
        line = resign_plan.total_budget_line(entries)
        planned = sum(e["planned_real_requests"] for e in entries.values())
        ceiling = sum(e["max_real_requests"] for e in entries.values())
        self.assertIn(f"{planned} real request(s) in total to claude, grok (up to {ceiling}", line)
        self.assertIn(f"共將對 claude、grok 發 {planned} 個真實請求", line)
        self.assertIsNone(resign_plan.total_budget_line({}))


class InitOutputTests(unittest.TestCase):
    def setUp(self):
        self.case = init_fixtures.InitTests(methodName="runTest")
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)

    def run_init(self, *args, present=None):
        case = self.case
        if present is None:
            return case.run_init(*args)
        def which(name):
            vendor = case.host.vendor_of(name)
            return str(case.host.bins[vendor]) if vendor in present else None
        with patch.object(shutil, "which", which):
            return case.run_init(*args)

    def test_total_budget_is_printed_before_any_probe(self):
        order = []
        def sweep(vendor, root, **kwargs):
            order.append(("probe", self.case.errors.getvalue()))
            return self.case.sweep(vendor, root, **kwargs)
        self.assertEqual(self.case.run_init(sweep=sweep), 0, self.case.errors.getvalue())
        first_probe_log = order[0][1]
        self.assertIn("real request(s) in total to claude, codex, gemini, grok", first_probe_log)
        lines = self.case.errors.getvalue().splitlines()
        total = next(i for i, line in enumerate(lines) if "in total to" in line)
        first_vendor = next(i for i, line in enumerate(lines) if "real request(s) planned" in line)
        self.assertLess(total, first_vendor)

    def test_first_trust_names_the_signer_before_it_is_recorded(self):
        self.assertEqual(self.case.run_init(), 0, self.case.errors.getvalue())
        log = self.case.errors.getvalue()
        for index, vendor in enumerate(resign.VENDORS):
            signer = self.case.host.signers[vendor]
            self.assertIn(f"omnilane: first trust for {vendor}: kind=developer-id, team={signer}", log)
            self.assertIn(f"首次信任 {vendor}：種類 developer-id、團隊 {signer}", log)

    def test_readiness_line_follows_installed_and_marks_absent_clis_optional(self):
        self.assertEqual(self.run_init(present={"claude"}), 20, self.case.errors.getvalue())
        lines = self.case.errors.getvalue().splitlines()
        installed = next(i for i, line in enumerate(lines) if line.startswith("omnilane: installed: true"))
        summary = lines[installed + 1]
        self.assertIn("ready to dispatch: claude (", summary)
        self.assertIn("not installed (optional): codex, gemini, grok", summary)
        self.assertIn("可派工：claude（", summary)
        self.assertIn("未安裝（選用）：codex、gemini、grok", summary)

    def test_failed_initialization_prints_no_readiness_line(self):
        self.assertEqual(self.case.run_init(smoke=(False, "fixture failure")), 30)
        self.assertNotIn("ready to dispatch", self.case.errors.getvalue())


class ReadinessLineTests(unittest.TestCase):
    def test_pending_and_vanished_vendors_are_not_called_ready_or_optional(self):
        summary = {"verified": {"after": {"claude": 36, "codex": 5, "gemini": 0, "grok": 7}},
                   "attention": [{"vendor": "codex", "reason": "verification-needed"},
                                 {"vendor": "gemini", "reason": "cli-not-installed"},
                                 {"vendor": "grok", "reason": "cli-not-installed"}]}
        line = resign.readiness_line(summary)
        self.assertIn("ready to dispatch: claude (36 rows)", line)
        self.assertIn("needs attention (see above): codex", line)
        self.assertIn("CLI missing but previously verified: grok", line)
        self.assertIn("not installed (optional): gemini", line)
        self.assertNotIn("codex (5 rows)", line)


class FirstTimeVendorGuidanceTests(unittest.TestCase):
    def summary(self, recorded_cli_path=None, channels=()):
        entry = {"cli": "/fixture/codex", "recorded_cli_path": recorded_cli_path,
                 "recorded_codesign": {"kind": "developer-id"} if recorded_cli_path else None,
                 "origin_channels": list(channels), "origin_reason": "origin-unapproved",
                 "codesign": {"kind": "developer-id", "valid": True, "signer": "TEST000001", "identifier": "codex"},
                 "gate": {"allowed": False}, "drifted": True}
        return {"vendors": {"codex": entry}, "held": ["codex"]}

    def test_adding_a_never_pinned_cli_gets_the_two_step_wording(self):
        [item] = verification_status.attention(20, self.summary())
        self.assertEqual(item["reason"], "review-executable-source")
        self.assertTrue(item["next_command"].startswith("omnilane resign --trust-origin codex (adding this CLI"),
                        item["next_command"])
        self.assertIn("types TRUST codex <team>", item["next_command"])
        self.assertIn("then run omnilane resign --vendor codex", item["next_command"])
        self.assertNotIn("loss", item["next_command"])

    def test_a_previously_pinned_cli_keeps_the_review_wording(self):
        [item] = verification_status.attention(20, self.summary("/fixture/old/codex"))
        self.assertEqual(item["next_command"], "omnilane resign --trust-origin codex (for the human operator "
                                               "to run in a terminal after reviewing the source or loss)")

    def test_first_time_message_keeps_the_same_command_and_confirmation(self):
        current = {"kind": "developer-id", "valid": True, "signer": "TEST000001", "identifier": "codex"}
        added = verification_status.origin_guidance("codex", "origin-unapproved", current, first_time=True)
        changed = verification_status.origin_guidance("codex", "origin-unapproved", current)
        self.assertEqual(added["next_command"], changed["next_command"])
        self.assertEqual(added["next_command"], "omnilane resign --trust-origin codex")
        self.assertIn("not set up on this host yet", added["message"])
        self.assertIn("type TRUST codex <team> only if that is the publisher you expect", added["message"])
        self.assertIn("這台還沒設定過這個 CLI", added["message_zh_tw"])
        # Signature failures never get the friendly wording, even on first use.
        invalid = verification_status.origin_guidance("codex", "invalid", current, first_time=True)
        self.assertIsNone(invalid["next_command"])
        self.assertNotIn("not set up on this host yet", invalid["message"])

    def test_first_time_vendor_requires_an_installed_unpinned_unapproved_cli(self):
        entry = self.summary()["vendors"]["codex"]
        self.assertTrue(verification_status.first_time_vendor(entry))
        self.assertFalse(verification_status.first_time_vendor(dict(entry, cli=None)))
        self.assertFalse(verification_status.first_time_vendor(dict(entry, recorded_cli_path="/x")))
        self.assertFalse(verification_status.first_time_vendor(dict(entry, origin_channels=[{"kind": "developer-id"}])))


class HelpTextTests(unittest.TestCase):
    def test_help_starts_with_the_first_time_step(self):
        result = subprocess.run(["bash", str(ROOT / "bin/omnilane"), "help"], capture_output=True, text=True,
                                timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertTrue(lines[2].lstrip().startswith("First time: omnilane resign --init --vendor <provider>"),
                        lines[:4])

    def test_installer_message_exists_in_every_language(self):
        for lang in ("en", "zh-TW", "zh-CN", "ja", "ko"):
            result = subprocess.run(["bash", "-c", "source scripts/lib/i18n.sh; msg first_time_next"],
                                    cwd=ROOT, capture_output=True, text=True, timeout=30,
                                    env=dict(os.environ, OMNILANE_LANG=lang))
            with self.subTest(lang=lang):
                self.assertIn("omnilane resign --init --vendor <", result.stdout)
                self.assertNotEqual(result.stdout.strip(), "first_time_next")


if __name__ == "__main__":
    unittest.main()
