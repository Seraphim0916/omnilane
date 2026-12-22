"""build copies a new row's transport shape from a named base row, or from a sibling of its vendor.

A new row names the base row whose shape it copies. When that row lost its score, build takes
any scored row of the same vendor; when the base scores no row of that vendor, it stops.
"""
import offline_env  # Activate suite isolation for direct file execution.
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "lib"))
sys.path.insert(0, str(REPO / "scripts"))
import aa_rebaseline  # noqa: E402

EXTRACT = REPO / json.loads(aa_rebaseline.REGISTRY.read_bytes())["snapshot"]["source"]["extract"]
TARGET = "claude/claude-fable-5-2-low"


class BuildShapeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads(aa_rebaseline.REGISTRY.read_bytes())

    def build(self, base, new_rows, extract=EXTRACT):
        with tempfile.TemporaryDirectory() as tmp:
            base_path = Path(tmp) / "base.json"
            base_path.write_text(json.dumps(base))
            output = Path(tmp) / "policy.json"
            args = SimpleNamespace(extract=str(extract), base=str(base_path), as_of=base["snapshot"]["as_of"],
                                   revision=1, approval="proposed")
            with patch.object(aa_rebaseline, "REGISTRY", output), \
                    patch.object(aa_rebaseline, "NEW_ROWS", new_rows), \
                    contextlib.redirect_stdout(io.StringIO()):
                aa_rebaseline.cmd_build(args)
            return output.read_bytes()

    def without(self, keep):
        return dict(self.registry, scored_configs=[r for r in self.registry["scored_configs"] if keep(r)])

    def test_mythos_rebuild_prefers_an_exact_measurement_at_that_effort(self):
        donors = [r for r in self.registry["scored_configs"]
                  if r["model"] == "claude-fable-5-2" and r["effort"] != "xhigh"]
        exact = {"high": (60.5, 61), "xhigh": (63.0, 63)}
        synthetic = {
            "claude-mythos-5-2-high": {"intelligenceIndex": 60.5, "intelligenceIndexIsEstimated": None},
            "claude-mythos-5-2-xhigh": {"intelligenceIndex": 63.0, "intelligenceIndexIsEstimated": False},
            "claude-mythos-5-2-low": {"intelligenceIndex": 49, "intelligenceIndexIsEstimated": True},
        }
        rows = aa_rebaseline.mythos_rows(donors, synthetic, "5.0.1", "2026-11-30", "fixture-evidence.md")
        self.assertEqual(len(rows), 5)
        for row in rows:
            self.assertEqual(row["transport_mapping"]["candidate_model_ids"], ["claude-mythos-5-2"])
            self.assertFalse(row["transport_mapping"]["runtime_verified"])
            if row["effort"] in exact:
                self.assertEqual(row["aa_slug"], "claude-mythos-5-2-" + row["effort"])
                self.assertEqual((row["score_raw"], row["score"]), exact[row["effort"]])
                self.assertFalse(row["estimated"])
                self.assertNotIn("proxy_of", row)
            else:
                donor = next(r for r in donors if r["effort"] == row["effort"])
                self.assertEqual((row["proxy_of"], row["score"]), ([donor["id"]], donor["score"]))
                self.assertTrue(row["estimated"])

    def test_rebuild_falls_back_if_a_previously_measured_mythos_score_is_withdrawn(self):
        slug = "claude-mythos-5-2-high"
        source = json.loads(EXTRACT.read_bytes())
        record = dict(source["records"]["claude-fable-5-2-high"], intelligenceIndex=59.9,
                      intelligenceIndexIsEstimated=None)
        with tempfile.TemporaryDirectory() as tmp, patch.object(aa_rebaseline, "REPO", Path(tmp).resolve()):
            extract = Path(tmp) / "extract.json"
            source["records"][slug] = record
            extract.write_text(json.dumps(source))
            previous = json.loads(self.build(self.registry, aa_rebaseline.NEW_ROWS, extract))
            measured = next(r for r in previous["scored_configs"] if r["aa_slug"] == slug)
            self.assertEqual((measured["score_raw"], measured["estimated"]), (59.9, False))

            for state in ("estimate", "absent"):
                with self.subTest(state=state):
                    if state == "estimate":
                        record["intelligenceIndexIsEstimated"] = True
                    else:
                        del source["records"][slug]
                    extract.write_text(json.dumps(source))
                    rebuilt = json.loads(self.build(previous, aa_rebaseline.NEW_ROWS, extract))
                    rows = [r for r in rebuilt["scored_configs"] if r["id"] == "claude/" + slug]
                    self.assertEqual(len(rows), 1)
                    self.assertEqual((rows[0]["proxy_of"], rows[0]["score_raw"], rows[0]["estimated"]),
                                     (["claude/claude-fable-5-2-high"], 58.05, True))

    def test_a_missing_shape_falls_back_to_a_scored_row_of_the_vendor(self):
        # Without the Fable 5.2 rows in the base, build adds them again from NEW_ROWS.
        base = self.without(lambda r: not r["id"].startswith("claude/claude-fable-5-2"))
        shape = "claude/claude-sonnet-5-5-low"
        present = [tuple(row[:-1]) + (shape,) if row[0] == TARGET else row
                   for row in aa_rebaseline.NEW_ROWS]
        self.assertIn(shape, {r["id"] for r in base["scored_configs"]})
        missing = [tuple(row[:-1]) + ("claude/no-such-row",) if row[0] == TARGET else row
                   for row in aa_rebaseline.NEW_ROWS]
        self.assertNotIn("claude/no-such-row", {r["id"] for r in base["scored_configs"]})
        rebuilt = self.build(base, missing)
        self.assertIn(TARGET, {r["id"] for r in json.loads(rebuilt)["scored_configs"]})
        self.assertEqual(rebuilt, self.build(base, present))

    def test_a_vendor_with_no_scored_base_row_stops_the_build(self):
        base = self.without(lambda r: r["vendor"] != "claude")
        with self.assertRaisesRegex(SystemExit, "which the base does not score, "
                                                "and the base scores no other claude row"):
            self.build(base, aa_rebaseline.NEW_ROWS)


if __name__ == "__main__":
    unittest.main()
