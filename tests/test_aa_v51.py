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
import caller_identity
import host_context
import probe_sweep


class Snapshot51(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry, cls.digest = aa_policy.load_registry(ROOT / "config/aa-model-policy.json")
        cls.rows = cls.registry["scored_configs"]
        cls.lanes = aa.lane_table(ROOT / "routing.yaml")
        cls.evidence = json.loads((ROOT / "docs/reports/aa-v5.1-lane-measures-2026-12-22.json").read_bytes())
        cls.records = json.loads((ROOT / cls.registry["snapshot"]["source"]["extract"]).read_text())["records"]

    def test_claude_56_extract_only_appends_the_two_families(self):
        reports = ROOT / "docs/reports"
        expected = json.loads((reports / "aa-v5.1-extract-2026-12-21.json").read_bytes())["records"]
        for family in ("opus", "sonnet"):
            capture = reports / f"aa-v5.1-{family}-5-6-extract-2026-12-22.json"
            records = json.loads(capture.read_bytes())["records"]
            for suffix in ("", "-xhigh", "-high", "-medium", "-low"):
                slug = f"claude-{family}-5-6{suffix}"
                self.assertNotIn(slug, expected)
                expected[slug] = records[slug]
        self.assertEqual(self.records, expected)

    def test_claude_56_exact_callers_and_unverified_targets(self):
        planned = {(p["model"], p["effort"]): p["config_id"] for p in probe_sweep.plan("claude")}
        aliases = {a["catalog_model"]: a for a in self.registry["aliases"] if a["catalog_vendor"] == "claude"}
        for model, scores in (("claude-opus-5-6", (65, 62, 61, 59, 59)),
                              ("claude-sonnet-5-6", (59, 57, 54, 49, 46))):
            self.assertEqual(host_context.exact_model("claude-code", model, self.registry,
                                                      host_context.load_aliases()), (model, None))
            self.assertIn(model, aa.VALUE_FAMILIES)
            candidates = []
            for effort, score in zip(("max", "xhigh", "high", "medium", "low"), scores):
                with self.subTest(model=model, effort=effort):
                    selector = caller_identity.read_selector(["claude", "--model", model, "--effort", effort])
                    row, error = caller_identity.resolve(self.registry, *selector)
                    self.assertIsNotNone(row, error)
                    slug = model if effort == "max" else f"{model}-{effort}"
                    cid = "claude/" + slug
                    candidates.append(cid)
                    self.assertEqual((row["id"], row["aa_slug"], row["score"]), (cid, slug, score))
                    self.assertEqual(row["fallback"], None if effort == "max" else "default")
                    self.assertEqual("Default Fallback" in self.records[slug]["name"], effort != "max")
                    self.assertFalse(row["estimated"])
                    self.assertEqual(aa.target_row(self.rows, *selector), row)
                    self.assertEqual(planned[model, effort], cid)
                    self.assertFalse(row["transport_mapping"]["runtime_verified"])
            self.assertCountEqual(aliases[model]["candidate_config_ids"], candidates)
            self.assertFalse(aliases[model]["runtime_verified"])

    def test_snapshot_uses_measured_helium_and_reference_only_tiers(self):
        snap = self.registry["snapshot"]
        self.assertEqual((snap["benchmark_version"], snap["as_of"]), ("5.1", "2026-12-22"))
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

    def test_lane_evidence_covers_the_pool_and_identifies_each_source(self):
        pool = aa.value_pool(self.rows)
        self.assertEqual(set(self.evidence["records"]), {r["aa_slug"] for r in pool})
        sourced = []
        for page in self.evidence["sources"]:
            self.assertTrue(page["source_url"].startswith("https://artificialanalysis.ai/models/"))
            self.assertTrue(page["fetched_at"].startswith("2026-12-22T"))
            sourced.extend(page["selected_slugs"])
        self.assertCountEqual(sourced, self.evidence["records"].keys())

    def test_each_active_chain_is_scored_and_all_seven_value_prefixes_match(self):
        self.assertEqual(len(self.lanes), 11)
        self.assertRegex((ROOT / "routing.yaml").read_text(), r"(?m)^arbitrate:\s+off\b")
        self.assertEqual(len(aa.VALUE_LANES), 7)
        self.assertTrue(aa.VALUE_LANES.keys() <= self.lanes.keys())
        for lane, chain in self.lanes.items():
            actual = [aa.target_row(self.rows, *candidate) for candidate in chain]
            self.assertNotIn(None, actual, lane)
            self.assertEqual(len(chain), len(set(chain)), lane)
            if lane in aa.VALUE_LANES:
                primary, _, secondary, _, _ = aa.VALUE_LANES[lane]
                measures = (primary, secondary) if secondary else (primary,)
                self.assertEqual(aa.LANE_MEASURES[lane][:len(measures)], measures, lane)
                picks, _ = aa.value_picks(lane, aa.value_pool(self.rows), self.evidence["records"],
                                          max(r["score"] for r in self.rows))
                self.assertTrue(picks, lane)
                self.assertEqual([r["id"] for r in actual[:len(picks)]], [r["id"] for r in picks], lane)


if __name__ == "__main__":
    unittest.main()
