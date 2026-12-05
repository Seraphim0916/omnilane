"""omnilane subscription detect / set / plan (offline: fake HOME, no provider requests)."""
import offline_env  # Activate suite isolation for direct file execution.
import base64
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "lib"))
import subscription_detect as sd  # noqa: E402
import subscription_plan as sp  # noqa: E402

FIXTURE = REPO / "tests" / "fixtures" / "subscription-plan-expected.routing.local.yaml"
EXTRACT = REPO / "docs" / "reports" / "aa-v5.0.2-extract-2026-12-01.json"
FIXTURE_TIERS = {"claude": "max_20x", "codex": "plus", "gemini": "pro", "grok": "premium"}

# Lanes where the rule's head differs from the controller's hand-made 2026-12-06 profile.
# Each is reported for a decision instead of bending the rule (see docs/subscription-profile.md).
KNOWN_DIFFERENCES = {
    "hardest-coding": ("gemini", "gemini-4-carbon-high", "-"),
    "triage": ("gemini", "gemini-4-hydrogen-high", "-"),
    "hard-judgment": ("claude", "claude-fable-5-2", "xhigh"),
    "consult": ("codex", "gpt-6.2-astra", "xhigh"),
    "ui-draft": ("gemini", "gemini-4-carbon-medium", "-"),
    "long-context": ("codex", "gpt-6.2-astra", "xhigh"),
    "fast-agentic": ("gemini", "gemini-4-hydrogen-high", "-"),
    "coding-overflow": ("grok", "grok-4.7", "high"),
}


def fake_jwt(claims: dict) -> str:
    def enc(obj):
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).decode().rstrip("=")
    return f"{enc({'alg': 'none'})}.{enc(claims)}.signature-not-checked"


class Detection(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="omnilane-subscription-")
        self.home = Path(self.tmp.name)
        self.tiers = sd.load_tiers()

    def tearDown(self):
        self.tmp.cleanup()

    def test_claude_reads_only_the_two_plan_keys(self):
        (self.home / ".claude.json").write_text(json.dumps({"oauthAccount": {
            "organizationType": "claude_max", "organizationRateLimitTier": "default_claude_max_20x",
            "emailAddress": "someone@example.com"}}))
        info = sd.detect_claude(self.home, self.tiers)
        self.assertEqual((info["plan"], info["pool_class"], info["confidence"]), ("ultra", "large", "high"))
        self.assertNotIn("example.com", json.dumps(info))

    def test_codex_reads_the_plan_claim_and_never_echoes_the_token(self):
        token = fake_jwt({"https://api.openai.com/auth": {"chatgpt_plan_type": "plus"}})
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "auth.json").write_text(json.dumps({"tokens": {"id_token": token}}))
        info = sd.detect_codex(self.home, self.tiers)
        self.assertEqual((info["plan"], info["pool_class"], info["confidence"]), ("plus", "small", "medium"))
        self.assertNotIn(token.split(".")[1], json.dumps(info))

    def test_codex_pro_claim_is_not_guessed_to_one_pro_tier(self):
        token = fake_jwt({"https://api.openai.com/auth": {"chatgpt_plan_type": "pro"}})
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "auth.json").write_text(json.dumps({"tokens": {"id_token": token}}))
        self.assertEqual(sd.detect_codex(self.home, self.tiers)["plan"], "unknown")

    def test_missing_or_broken_files_are_unknown(self):
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "auth.json").write_text("{not json")
        for info in (sd.detect_claude(self.home, self.tiers), sd.detect_codex(self.home, self.tiers)):
            self.assertEqual((info["plan"], info["confidence"]), ("unknown", "none"))

    def test_gemini_and_grok_are_capability_based(self):
        outputs = {("agy", "models"): "gemini-4-neon-high\ngemini-4-hydrogen-low\n", ("agy", "usage"): "Neon 87%\n",
                   ("grok", "models"): "grok-4.7 (default)\n"}
        info = sd.detect(self.home, run=lambda argv: outputs.get(tuple(argv)), tiers=self.tiers)
        self.assertEqual(info["gemini"]["plan"], "unknown")
        self.assertEqual(info["gemini"]["models_available"], ["gemini-4-hydrogen", "gemini-4-neon"])
        self.assertIn("87%", info["gemini"]["note"])
        self.assertEqual((info["grok"]["plan"], info["grok"]["models_available"]), ("unknown", ["grok-4.7"]))

    def test_missing_listing_commands_are_unknown(self):
        info = sd.detect(self.home, run=lambda argv: None, tiers=self.tiers)
        self.assertEqual((info["gemini"]["confidence"], info["grok"]["confidence"]), ("none", "none"))


class Declarations(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="omnilane-subscription-")
        self.env = dict(os.environ, OMNILANE_HOME=str(Path(self.tmp.name) / "home"))
        self.old = os.environ.get("OMNILANE_HOME")
        os.environ["OMNILANE_HOME"] = self.env["OMNILANE_HOME"]

    def tearDown(self):
        if self.old is None:
            os.environ.pop("OMNILANE_HOME", None)
        else:
            os.environ["OMNILANE_HOME"] = self.old
        self.tmp.cleanup()

    def test_set_show_and_clear(self):
        self.assertEqual(sd.main(["set", "claude=max_20x", "codex=plus"]), 0)
        self.assertEqual(sd.load_declared(), {"claude": "ultra", "codex": "plus"})
        path = sd.store_path()
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(path.parent.stat().st_mode), 0o700)
        self.assertEqual(sd.main(["set", "codex=auto"]), 0)
        self.assertEqual(sd.load_declared(), {"claude": "ultra"})

    def test_unknown_tier_or_vendor_is_rejected(self):
        self.assertEqual(sd.main(["set", "claude=max_99x"]), 2)
        self.assertEqual(sd.main(["set", "openai=plus"]), 2)
        self.assertEqual(sd.load_declared(), {})

    def test_declaration_overrides_detection(self):
        tiers = sd.load_tiers()
        detected = {"codex": {"plan": "plus", "pool_class": "small", "models_available": [], "confidence": "medium"}}
        eff = sd.effective(detected, {"codex": "pro_500"}, tiers)
        self.assertEqual((eff["codex"]["plan"], eff["codex"]["pool_class"], eff["codex"]["source"]),
                         ("pro_500", "large", "declared"))


class Plan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tiers = sd.load_tiers()
        cls.tiers = tiers
        eff = sd.effective({}, {v: sd.resolve_tier(tiers, v, t) or t for v, t in FIXTURE_TIERS.items()}, tiers)
        cls.profile = sp.Profile(eff, tiers)
        cls.eff = eff
        cls.plan = {item["lane"]: item for item in sp.plan_lanes(
            cls.profile, REPO / "routing.yaml", REPO / "config" / "aa-model-policy.json", EXTRACT)}
        cls.fixture = {lane: rows[0] for lane, (rows, _, _) in sp.parse_routing(FIXTURE).items()}

    def test_heads_match_the_hand_made_profile_or_are_listed_differences(self):
        for lane, item in self.plan.items():
            head = tuple(item["head"])
            if lane in KNOWN_DIFFERENCES:
                self.assertEqual(head, KNOWN_DIFFERENCES[lane], lane)
                continue
            expected = self.fixture.get(lane)
            if expected is None:
                self.assertFalse(item["override"], f"{lane}: fixture keeps the shipped line")
            else:
                self.assertEqual(head, expected, lane)

    def test_no_small_pool_heads_a_high_volume_lane(self):
        for lane in sp.HIGH_VOLUME & set(self.plan):
            row = tuple(self.plan[lane]["head"])
            self.assertNotIn(self.profile.pool(row), ("small", "unknown"), lane)

    def test_purpose_lanes_avoid_the_largest_pool(self):
        self.assertEqual(self.profile.largest, {"claude"})
        for lane in sp.PURPOSE_BOUND & set(self.plan):
            self.assertNotEqual(self.plan[lane]["head"][0], "claude", lane)

    def test_overrides_keep_only_callable_rows_and_every_callable_vendor(self):
        for item in self.plan.values():
            if not item["override"]:
                continue
            rows = [tuple(r) for r in item["chain"]]
            self.assertTrue(all(self.profile.callable(r) for r in rows), item["lane"])
            shipped_vendors = {r[0] for r in sp.parse_routing(REPO / "routing.yaml")[item["lane"]][0]
                               if self.profile.callable(r)}
            self.assertEqual({r[0] for r in rows}, shipped_vendors, item["lane"])

    def test_enterprise_only_gemini_rows_are_not_callable_on_personal_tiers(self):
        self.assertFalse(self.profile.callable(("gemini", "gemini-4-argon-high", "-")))
        self.assertTrue(self.profile.callable(("gemini", "gemini-4-neon-high", "-")))

    def test_top_tiers_keep_every_shipped_line(self):
        tiers = self.tiers
        eff = sd.effective({}, dict(tiers["default_assumes"], grok="ultra"), tiers)
        plan = sp.plan_lanes(sp.Profile(eff, tiers), REPO / "routing.yaml",
                             REPO / "config" / "aa-model-policy.json", EXTRACT)
        self.assertEqual({i["lane"] for i in plan if i["override"]}, set(),
                         "the shipped table is ordered for the top personal tiers")


class Apply(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="omnilane-subscription-apply-")
        self.old = os.environ.get("OMNILANE_HOME")
        os.environ["OMNILANE_HOME"] = str(Path(self.tmp.name) / "home")
        self.local = Path(os.environ["OMNILANE_HOME"]) / "routing.local.yaml"
        self.local.parent.mkdir(parents=True)
        self.local.write_text("# previous\n")
        self.real_dry_run = sp.dry_run_lanes

    def tearDown(self):
        sp.dry_run_lanes = self.real_dry_run
        if self.old is None:
            os.environ.pop("OMNILANE_HOME", None)
        else:
            os.environ["OMNILANE_HOME"] = self.old
        self.tmp.cleanup()

    def test_failed_dry_run_restores_the_previous_file(self):
        sp.dry_run_lanes = lambda lanes: lanes[:1]
        self.assertEqual(sp.apply("triage: claude claude-haiku-5-5 high\n", ["triage"]), 1)
        self.assertEqual(self.local.read_text(), "# previous\n")

    def test_successful_apply_writes_and_keeps_a_backup(self):
        sp.dry_run_lanes = lambda lanes: []
        self.assertEqual(sp.apply("triage: claude claude-haiku-5-5 high\n", ["triage"]), 0)
        self.assertIn("triage:", self.local.read_text())
        backups = list(self.local.parent.glob("routing.local.yaml.bak-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), "# previous\n")

    def test_plan_without_apply_writes_nothing(self):
        env = dict(os.environ, HOME=str(Path(self.tmp.name)), PATH="/usr/bin:/bin")
        done = subprocess.run([sys.executable, str(REPO / "scripts" / "lib" / "subscription_detect.py"), "plan"],
                              env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("not written; add --apply", done.stdout)
        self.assertEqual(self.local.read_text(), "# previous\n")


class TierData(unittest.TestCase):
    def test_every_tier_cites_a_source_and_short_quotes(self):
        tiers = sd.load_tiers()
        for vendor, spec in tiers["vendors"].items():
            for tier_id, tier in spec["tiers"].items():
                self.assertTrue(tier["sources"], f"{vendor}/{tier_id}")
                self.assertIn(tier["pool_class"], ("large", "medium", "small"))
                for src in tier["sources"]:
                    self.assertTrue(src["url"].startswith("https://"))
                    self.assertLess(len(src["quote"].split()), 15, src["quote"])

    def test_default_assumes_names_existing_top_tiers(self):
        tiers = sd.load_tiers()
        for vendor, tier in tiers["default_assumes"].items():
            if tiers["vendors"][vendor]["tiers"]:
                self.assertEqual(tiers["vendors"][vendor]["tiers"][tier]["pool_class"], "large", vendor)


if __name__ == "__main__":
    unittest.main()
