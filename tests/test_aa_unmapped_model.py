"""Known Argon selectors remain candidates until each host proves transport."""

import offline_env
import argparse
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("aa_unmapped", ROOT / "scripts/aa_rebaseline.py")
aa = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(aa)


class UnmappedModelTests(unittest.TestCase):
    def test_build_adds_measured_row_with_selector_but_without_transport_proof(self):
        base = json.loads(aa.REGISTRY.read_text())
        cid = "gemini/gemini-4-argon"
        later_models = {"gemini-helium", "claude-opus-5-6", "claude-sonnet-5-6"}
        base["scored_configs"] = [r for r in base["scored_configs"] if r["model"] not in later_models]
        legacy = next(r.copy() for r in base["aliases"]
                      if r["catalog_model"] in ("gemini-4-argon", "gemini-4-argon-high"))
        legacy.update(catalog_model="gemini-4-argon", catalog_source="scripts/aa_rebaseline.py",
                      source_kind="aa_model_not_runtime_identity")
        base["scored_configs"] = [r for r in base["scored_configs"]
                                  if r["id"] not in (cid, "gemini/gemini-4-argon-medium")]
        base["aliases"] = [r for r in base["aliases"] if not r["catalog_model"].startswith("gemini-4-argon")]
        base["aliases"].append(legacy)
        with tempfile.TemporaryDirectory(prefix="aa-unmapped-") as temp:
            registry = Path(temp) / "policy.json"
            registry.write_text(json.dumps(base))
            args = argparse.Namespace(
                base=str(registry),
                extract=str(ROOT / "docs/reports/aa-v5.0.2-extract-2026-12-13.json"),
                as_of="2026-12-13", revision=1, approval="approved",
            )
            # Replay the historical release before Helium and Claude 5.6 existed.
            historical = [r for r in aa.NEW_ROWS if r[2] not in later_models]
            with patch.object(aa, "REGISTRY", registry), patch.object(aa, "NEW_ROWS", historical), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(aa.cmd_build(args), 0)
                first = registry.read_bytes()
                self.assertEqual(aa.cmd_build(args), 0)
                self.assertEqual(first, registry.read_bytes())
            result = json.loads(first)
        row = next(r for r in result["scored_configs"] if r["id"] == cid)
        self.assertEqual((row["score_raw"], row["score"], row["estimated"]), (50.51, 51, False))
        self.assertEqual(row["transport_mapping"]["candidate_model_ids"], ["gemini-4-argon-high"])
        self.assertEqual(row["transport_mapping"]["status"], "unknown")
        self.assertFalse(row["transport_mapping"]["runtime_verified"])
        self.assertNotIn(row, aa.value_pool(result["scored_configs"]))  # withdrawn from the current pool
        alias = next(r for r in result["aliases"] if r["catalog_model"] == "gemini-4-argon-high")
        self.assertFalse(any(r["catalog_model"] == "gemini-4-argon" for r in result["aliases"]))
        self.assertEqual(alias["candidate_config_ids"], [cid])
        self.assertEqual(alias["catalog_source"], "scripts/configure.sh")
        self.assertEqual(alias["status"], "unknown")
        self.assertIsNone(alias["resolved_config_id"])
        self.assertFalse(alias["runtime_verified"])
        med = next(r for r in result["scored_configs"] if r["id"] == "gemini/gemini-4-argon-medium")
        self.assertEqual((med["score_raw"], med["score"], med["estimated"]), (47.71, 48, False))
        self.assertEqual(med["transport_mapping"]["candidate_model_ids"], ["gemini-4-argon-medium"])
        self.assertFalse(med["transport_mapping"]["runtime_verified"])
        argon = [r for r in result["scored_configs"] if r["model"] == "gemini-4-argon"]
        self.assertEqual([r["effort"] for r in argon if not r.get("score_source")], ["high", "medium"])
        bounded = [r for r in argon if r.get("score_source") == "upper-bound"]
        self.assertEqual({r["effort"] for r in bounded}, {"low"})
        for bound in bounded:
            self.assertEqual(bound["bound_from"], "gemini/gemini-4-argon-medium")
            self.assertEqual(bound["score"], med["score"])
            self.assertFalse(bound["authority_eligible"])
            self.assertFalse(bound["transport_mapping"]["runtime_verified"])
            self.assertNotIn(bound, aa.value_pool(result["scored_configs"]))
        self.assertFalse(any(r["model"] == "gemini-4-argon" for r in result["unknown_configs"]))


if __name__ == "__main__":
    unittest.main()
