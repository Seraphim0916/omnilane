"""The v5.1 route table, published scores and local transport proof are distinct."""
import offline_env
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts"))
import aa_policy
import aa_rebaseline as aa
import build_overlay


class Snapshot51(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry, cls.digest = aa_policy.load_registry(ROOT / "config/aa-model-policy.json")
        cls.rows = cls.registry["scored_configs"]
        cls.lanes = aa.lane_table(ROOT / "routing.yaml")
        cls.records = json.loads((ROOT / cls.registry["snapshot"]["source"]["extract"]).read_text())["records"]

    def test_snapshot_uses_measured_helium_and_reference_only_tiers(self):
        snap = self.registry["snapshot"]
        self.assertEqual((snap["benchmark_version"], snap["as_of"]), ("5.1", "2026-12-19"))
        measured = {r["effort"]: r for r in self.rows if r["model"] == "gemini-helium"}
        self.assertEqual(set(measured), {"xhigh", "high", "medium", "low"})
        for tier, row in measured.items():
            selector = "gemini-helium-" + tier
            self.assertEqual(row["score_raw"], round(self.records[row["aa_slug"]]["intelligenceIndex"], 2))
            self.assertFalse(row["estimated"])
            self.assertFalse(row["transport_mapping"]["runtime_verified"])
            self.assertEqual(build_overlay.PROVEN[row["id"]][1], selector)
        refs = {r["aa_slug"] for r in self.registry["reference_configs"]}
        self.assertNotIn("gemini-helium", refs)
        self.assertEqual(measured["xhigh"]["score"], 55)
        self.assertTrue({"gemini-helium-minimal", "muse-wonder-full",
                         "muse-wonder", "muse-wonder-high", "muse-ember-1-1"} <= refs)
        self.assertFalse(any("argon" in row["id"] for row in self.rows))
        self.assertFalse(any("argon" in cid for cid in build_overlay.PROVEN))

    def test_no_operator_escape_for_unproven_helium_or_withdrawn_argon(self):
        for model in ("gemini-helium", "gemini-4-argon"):
            for effort in ("xhigh", "high", "medium", "low", "minimal"):
                selector = model + "-" + effort
                with self.subTest(selector=selector):
                    result = aa_policy.decide(self.registry, self.digest, vendor="gemini", model=selector,
                                              effort=None, caller=None, caller_sha256=None,
                                              operator_asserted_human=True)
                    self.assertFalse(result["allowed"])
                    self.assertNotEqual(result["code"], "operator-asserted-human-exemption")

    def test_each_active_chain_is_scored_and_all_six_value_prefixes_match(self):
        self.assertEqual(len(self.lanes), 11)
        self.assertRegex((ROOT / "routing.yaml").read_text(), r"(?m)^arbitrate:\s+off\b")
        value_lanes = set(aa.VALUE_LANES) - {"fast-agentic"}
        self.assertEqual(len(value_lanes), 6)
        for lane, chain in self.lanes.items():
            actual = [aa.target_row(self.rows, *candidate) for candidate in chain]
            self.assertNotIn(None, actual, lane)
            self.assertEqual(len(chain), len(set(chain)), lane)
            if lane in value_lanes:
                picks, _ = aa.value_picks(lane, aa.value_pool(self.rows), self.records,
                                          max(r["score"] for r in self.rows))
                self.assertTrue(picks, lane)
                self.assertEqual([r["id"] for r in actual[:len(picks)]], [r["id"] for r in picks], lane)


if __name__ == "__main__":
    unittest.main()
