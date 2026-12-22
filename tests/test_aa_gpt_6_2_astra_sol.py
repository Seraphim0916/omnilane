#!/usr/bin/env python3
"""Offline contract tests for GPT-6.2 Astra and GPT-6.2 Sol in the approved AA snapshot."""

from __future__ import annotations

import offline_env  # noqa: F401
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts/lib"))

import aa_policy  # noqa: E402
import aa_rebaseline  # noqa: E402
import build_overlay  # noqa: E402
import caller_identity  # noqa: E402
import probe_sweep  # noqa: E402


EXPECTED_ASTRA_63 = {
    "codex/gpt-6-3-astra": ("max", 61.46, 61),
    "codex/gpt-6-3-astra-xhigh": ("xhigh", 58.93, 59),
    "codex/gpt-6-3-astra-high": ("high", 57.64, 58),
    "codex/gpt-6-3-astra-medium": ("medium", 53.68, 54),
    "codex/gpt-6-3-astra-low": ("low", 38.63, 39),
}

EXPECTED_SOL_62 = {
    "codex/gpt-6-2-sol": ("max", 53.81, 54),
    "codex/gpt-6-2-sol-xhigh": ("xhigh", 51.79, 52),
    "codex/gpt-6-2-sol-high": ("high", 51.06, 51),
    "codex/gpt-6-2-sol-medium": ("medium", 47.89, 48),
    "codex/gpt-6-2-sol-low": ("low", 35.91, 36),
}


class GPT62AstraSolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry, cls.digest = aa_policy.load_registry(ROOT / "config/aa-model-policy.json")
        cls.rows = {row["id"]: row for row in cls.registry["scored_configs"]}
        cls.lanes = {}
        for line in (ROOT / "routing.yaml").read_text(encoding="utf-8").splitlines():
            match = re.match(r"^([a-z-]+):\s*([^#]+)", line)
            if match:
                cls.lanes[match.group(1)] = [item.strip() for item in match.group(2).split("|")]

    def test_snapshot_identity_and_counts(self) -> None:
        self.assertEqual(self.registry["snapshot"]["id"], "aa-v5.1-2026-12-22-v1")
        self.assertEqual(self.registry["snapshot"]["benchmark_version"], "5.1")
        self.assertEqual(self.registry["snapshot"]["as_of"], "2026-12-22")
        self.assertEqual(len(self.registry["scored_configs"]), 80)
        self.assertEqual(self.registry["coverage"]["by_vendor"], {
            "codex": 22, "claude": 35, "gemini": 20, "grok": 3,
        })
        self.assertEqual(self.registry["coverage"]["aliases"], 76)

    def test_ten_measured_astra_and_sol_rows_and_no_non_reasoning_rows(self) -> None:
        for model, expected in (("gpt-6.3-astra", EXPECTED_ASTRA_63), ("gpt-6.2-sol", EXPECTED_SOL_62)):
            for cid, (effort, raw, score) in expected.items():
                with self.subTest(config_id=cid):
                    self.assertIn(cid, self.rows)
                    row = self.rows[cid]
                    self.assertEqual(row["vendor"], "codex")
                    self.assertEqual(row["model"], model)
                    self.assertEqual(row["effort"], effort)
                    self.assertEqual(row["reasoning"], "reasoning")
                    self.assertEqual((row["score_raw"], row["score"], row["estimated"]), (raw, score, False))
                    self.assertTrue(aa_policy.authority_eligible(row))
                    self.assertEqual(row["transport_mapping"]["candidate_model_ids"], [model])
                    self.assertFalse(row["transport_mapping"]["runtime_verified"])
            self.assertFalse(any(
                r["model"] == model and r["reasoning"] == "non-reasoning"
                for r in self.registry["scored_configs"]
            ))

    def test_aliases_proven_and_probe_plan_include_gpt_6_2(self) -> None:
        aliases = {(a["catalog_vendor"], a["catalog_model"]): a for a in self.registry["aliases"]}
        for model, expected in (("gpt-6.3-astra", EXPECTED_ASTRA_63), ("gpt-6.2-sol", EXPECTED_SOL_62)):
            self.assertIn(("codex", model), aliases)
            self.assertEqual(set(aliases[("codex", model)]["candidate_config_ids"]), set(expected))
            for cid in expected:
                self.assertIn(cid, build_overlay.PROVEN)
        planned = {(item["model"], item["effort"]) for item in probe_sweep.plan("codex")}
        for model in ("gpt-6.3-astra", "gpt-6.2-sol"):
            for effort in ("max", "xhigh", "high", "medium", "low"):
                self.assertIn((model, effort), planned)
            self.assertNotIn((model, "none"), planned)

    def test_caller_identity_resolution_and_floors(self) -> None:
        for model, expected_floor in (("gpt-6.3-astra", 39), ("gpt-6.2-sol", 36)):
            floor = caller_identity.floor_row(self.registry, "codex", model)
            self.assertIsNotNone(floor)
            self.assertEqual((floor["effort"], floor["score"]), ("low", expected_floor))
            for effort in ("low", "medium", "high", "xhigh", "max"):
                row, err = caller_identity.resolve(self.registry, "codex", model, effort)
                self.assertIsNotNone(row, err)
                self.assertEqual(err, "")
            for unsupported in ("none", "ultra", None):
                row, err = caller_identity.resolve(self.registry, "codex", model, unsupported)
                self.assertIsNone(row)
                self.assertTrue(err)

    def test_retired_astra_and_sol_deny_authority(self):
        for model in ("gpt-6-astra", "gpt-6.2-astra", "gpt-6.1-sol"):
            self.assertFalse(any(r["model"] == model for r in self.rows.values()))
            self.assertIsNone(caller_identity.floor_row(self.registry, "codex", model))
            self.assertTrue(any(r["model"] == model for r in self.registry["unknown_configs"]))
        self.assertEqual(self.rows["codex/gpt-6-1-terra-high"]["score"], 38)
        self.assertEqual(self.rows["codex/gpt-6-luna-high"]["score"], 19)

    def test_updated_lanes_and_no_max_effort_in_default_chains(self) -> None:
        self.assertEqual(self.lanes["hardest-coding"][:4], [
            "claude claude-opus-5-6 high", "claude claude-opus-5-6 medium",
            "gemini gemini-4-carbon-high -", "codex gpt-6.3-astra medium"])
        self.assertEqual(self.lanes["bulk-mechanical"][:3], [
            "codex gpt-6.2-sol high", "codex gpt-6.2-sol medium", "codex gpt-6.3-astra low"])
        self.assertEqual(self.lanes["hard-judgment"][:3], [
            "claude claude-opus-5-6 xhigh", "claude claude-fable-5-2 xhigh", "claude claude-fable-5-2 high"])
        self.assertEqual(self.lanes["long-context"][:3], [
            "codex gpt-6.2-sol high", "codex gpt-6.2-sol low", "codex gpt-6-luna xhigh"])
        self.assertEqual(self.lanes["consult"][:6], [
            "claude claude-opus-5-6 xhigh",
            "codex gpt-6.3-astra xhigh", "codex gpt-6.3-astra high", "codex gpt-6.2-sol xhigh",
            "claude claude-fable-5-2 xhigh", "claude claude-opus-5-5 xhigh"])
        self.assertEqual(self.lanes["fast-agentic"][:5], [
            "claude claude-opus-5-6 low", "claude claude-sonnet-5-6 low",
            "gemini gemini-helium-medium -", "gemini gemini-helium-low -", "codex gpt-6.2-sol medium"])
        for lane, chain in self.lanes.items():
            for item in chain:
                parts = item.split()
                if len(parts) >= 3:
                    self.assertNotEqual(parts[2], "max", f"{lane} contains max effort: {item}")


if __name__ == "__main__":
    unittest.main()
