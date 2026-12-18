"""Regression coverage for the 2026-12-13 scoped AA score refresh and GPT-6.3 Astra routing/subscription/catalog support."""
from __future__ import annotations

import offline_env  # Keep tests isolated.
import hashlib
import json
import re
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts/lib"))

import aa_model_names  # noqa: E402
import aa_policy  # noqa: E402
import aa_rebaseline  # noqa: E402
import build_overlay  # noqa: E402
import caller_identity  # noqa: E402
import probe_sweep  # noqa: E402
import subscription_detect  # noqa: E402
import subscription_plan  # noqa: E402


EXPECTED_ASTRA_63 = {
    "codex/gpt-6-3-astra": ("max", 61.46, 61),
    "codex/gpt-6-3-astra-xhigh": ("xhigh", 58.93, 59),
    "codex/gpt-6-3-astra-high": ("high", 57.64, 58),
    "codex/gpt-6-3-astra-medium": ("medium", 53.68, 54),
    "codex/gpt-6-3-astra-low": ("low", 38.63, 39),
}


class ScopedScores(unittest.TestCase):
    def test_observations_and_distinct_efforts(self):
        reg = json.loads((ROOT / 'config/aa-model-policy.json').read_bytes())
        source = reg['snapshot']['source']
        data = (ROOT / source['extract']).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), source['extract_sha256'])
        records = json.loads(data)['records']
        self.assertEqual(len(records), 65)
        for model, expected in (
            ('gpt-6.3-astra', dict(low=39, medium=54, high=58, xhigh=59, max=61)),
            ('grok-4.7', dict(xhigh=34, high=33, low=28)),
        ):
            actual = {r['effort']: r['score'] for r in reg['scored_configs'] if r['model'] == model}
            self.assertEqual(actual, expected)
        refs = [r for r in reg['reference_configs'] if r['vendor'] == 'muse']
        self.assertEqual({r['aa_slug']: r['score'] for r in refs},
                         {'muse-wonder-full': 46, 'muse-wonder': 40, 'muse-wonder-high': 36, 'muse-ember-1-1': 37})
        self.assertFalse(any(r['effort'] == 'persistent' for r in reg['reference_configs']))
        self.assertTrue(all(r['authority_eligible'] is False for r in refs))
        self.assertFalse(any(r['vendor'] == 'muse' or r['model'] == 'grok-4.3' for r in reg['scored_configs']))
        unscored = [r for r in reg['unknown_configs'] if r['model'] in ('grok-4.3', 'muse-spark-1.3')]
        self.assertEqual(len(unscored), 5)
        self.assertTrue(all(r['score'] is None and r['authority_eligible'] is False for r in unscored))
        for row in reg['scored_configs'] + refs:
            if row.get('aa_slug') in records:
                item = records[row['aa_slug']]
                self.assertEqual(row['score_raw'], round(item['intelligenceIndex'], 2))
                self.assertEqual(row['effort'], item['effort_label'])
                self.assertFalse(row['transport_mapping']['runtime_verified'])

    def test_gpt_6_3_astra_catalog_alias_proven_and_transport_compat(self):
        reg, _ = aa_policy.load_registry(ROOT / "config/aa-model-policy.json")
        aliases = {(a["catalog_vendor"], a["catalog_model"]): a for a in reg["aliases"]}
        self.assertIn(("codex", "gpt-6.3-astra"), aliases)
        self.assertEqual(set(aliases[("codex", "gpt-6.3-astra")]["candidate_config_ids"]), set(EXPECTED_ASTRA_63))
        self.assertNotIn("codex/gpt-6-3-astra-persistent", aliases[("codex", "gpt-6.3-astra")]["candidate_config_ids"])

        for cid in EXPECTED_ASTRA_63:
            self.assertIn(cid, build_overlay.PROVEN)
        self.assertNotIn("codex/gpt-6-3-astra-persistent", build_overlay.PROVEN)

        planned = {(item["model"], item["effort"]) for item in probe_sweep.plan("codex")}
        for effort in ("max", "xhigh", "high", "medium", "low"):
            self.assertIn(("gpt-6.3-astra", effort), planned)
        for unsupported in ("persistent", "none"):
            self.assertNotIn(("gpt-6.3-astra", unsupported), planned)

        archive = json.loads((ROOT / "config/transport-compatibility.json").read_bytes())
        selectors = archive["snapshots"][reg["snapshot"]["id"]]["selectors"]
        for cid, (effort, _, _) in EXPECTED_ASTRA_63.items():
            self.assertEqual(selectors[cid], {
                "cli_flag": None,
                "runtime_effort": effort,
                "runtime_model": "gpt-6.3-astra",
                "selector_type": "model_and_effort",
                "vendor": "codex",
            })

    def test_gpt_6_3_astra_configure_catalog_and_caller_identity(self):
        reg, _ = aa_policy.load_registry(ROOT / "config/aa-model-policy.json")
        configure_text = (ROOT / "scripts/configure.sh").read_text(encoding="utf-8")
        match = re.search(r"^CODEX_MODELS=\(([^\n]*)\)", configure_text, re.MULTILINE)
        self.assertIsNotNone(match)
        codex_models = re.findall(r'"([^"]+)"', match.group(1))
        self.assertEqual(codex_models[0], "gpt-6.3-astra")
        self.assertIn("gpt-6.2-astra", codex_models)

        names = aa_model_names.known(reg)
        self.assertEqual(aa_model_names.classify(names, aa_model_names.inexact(reg, names), "codex", "gpt-6.3-astra"), "known")

        floor = caller_identity.floor_row(reg, "codex", "gpt-6.3-astra")
        self.assertIsNotNone(floor)
        self.assertEqual((floor["effort"], floor["score"]), ("low", 39))
        for effort in ("low", "medium", "high", "xhigh", "max"):
            row, err = caller_identity.resolve(reg, "codex", "gpt-6.3-astra", effort)
            self.assertIsNotNone(row, err)
            self.assertEqual(err, "")
        for unsupported in ("persistent", "none", "ultra", None):
            row, err = caller_identity.resolve(reg, "codex", "gpt-6.3-astra", unsupported)
            self.assertIsNone(row)
            self.assertTrue(err)

    def test_gpt_6_3_astra_subscription_tiers_and_routing_lanes(self):
        tiers = subscription_detect.load_tiers()
        codex_tiers = tiers["vendors"]["codex"]["tiers"]
        for tier_name in ("plus", "pro_100", "pro_200", "pro_500"):
            with self.subTest(tier=tier_name):
                self.assertIn("gpt-6.3-astra", codex_tiers[tier_name]["routed_models"])
                eff = subscription_detect.effective({}, {"codex": tier_name}, tiers)
                profile = subscription_plan.Profile(eff, tiers)
                self.assertTrue(profile.callable(("codex", "gpt-6.3-astra", "xhigh")))

        self.assertIn("gpt-6.3-astra", aa_rebaseline.VALUE_FAMILIES)
        lanes = aa_rebaseline.lane_table(ROOT / "routing.yaml")
        self.assertEqual(lanes["consult"][:4], [
            ("codex", "gpt-6.3-astra", "xhigh"),
            ("codex", "gpt-6.3-astra", "high"),
            ("codex", "gpt-6.2-sol", "xhigh"),
            ("claude", "claude-fable-5-2", "xhigh"),
        ])
        # Value-lane heads stay on measured sub-benchmarks while GPT-6.3 Astra sub-benchmarks are unpublished.
        self.assertEqual(lanes["hardest-coding"][0], ("gemini", "gemini-4-carbon-high", None))
        self.assertEqual(lanes["bulk-mechanical"][0], ("codex", "gpt-6.2-sol", "medium"))
        self.assertEqual(lanes["long-context"][0], ("codex", "gpt-6.2-sol", "high"))
        self.assertEqual(lanes["ui-draft"][0], ("gemini", "gemini-4-carbon-medium", None))

        for lane in ("hardest-coding", "hard-judgment", "taste-final", "consult", "ui-draft", "long-context"):
            self.assertIn(("codex", "gpt-6.3-astra", "xhigh"), lanes[lane], lane)
        self.assertIn(("codex", "gpt-6.3-astra", "low"), lanes["bulk-mechanical"])
        self.assertIn(("codex", "gpt-6.3-astra", "medium"), lanes["fast-agentic"])
        self.assertIn(("codex", "gpt-6.3-astra", "low"), lanes["fast-agentic"])

        # Neither max nor persistent may appear in any default routing lane.
        for lane, chain in lanes.items():
            for vendor, model, effort in chain:
                self.assertNotIn(effort, ("max", "persistent"), f"{lane}: {vendor} {model} {effort}")


if __name__ == "__main__":
    unittest.main()
