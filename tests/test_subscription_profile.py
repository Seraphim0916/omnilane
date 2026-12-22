"""omnilane subscription detect / set / plan (offline: fake HOME, no provider requests)."""
import offline_env  # Activate suite isolation for direct file execution.
import base64
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "lib"))
import subscription_detect as sd  # noqa: E402
import subscription_plan as sp  # noqa: E402

FIXTURE = REPO / "tests" / "fixtures" / "subscription-plan-expected.routing.local.yaml"
EXTRACT = REPO / "docs" / "reports" / "aa-v5.1-lane-measures-2026-12-22.json"
FIXTURE_TIERS = {"claude": "max_20x", "codex": "plus", "gemini": "pro", "grok": "premium"}

# Lanes where the rule's head differs from the controller's hand-made 2026-12-06 profile.
# Each is reported for a decision instead of bending the rule (see docs/subscription-profile.md).
KNOWN_DIFFERENCES = {
    "hardest-coding": ("claude", "claude-opus-5-6", "high"),
    "triage": ("claude", "claude-haiku-5-5", "low"),
    "hard-judgment": ("claude", "claude-opus-5-6", "xhigh"),
    "consult": ("codex", "gpt-6.3-astra", "xhigh"),
    "ui-draft": ("gemini", "gemini-4-carbon-medium", "-"),
    "fast-agentic": ("claude", "claude-opus-5-6", "low"),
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

    def test_codex_plan_types_follow_openais_own_names(self):
        # openai/codex tui/src/status/helpers.rs: prolite = "Pro 100", pro = "Pro 200", promax = "Pro 500".
        (self.home / ".codex").mkdir()
        cases = [("plus", "plus", "small"), ("prolite", "pro_100", "medium"), ("pro", "pro_200", "large"),
                 ("promax", "pro_500", "large"), ("team", "unknown", "unknown")]
        for claim, plan, pool in cases:
            with self.subTest(claim=claim):
                (self.home / ".codex" / "auth.json").write_text(json.dumps({"tokens": {"id_token": fake_jwt(
                    {"https://api.openai.com/auth": {"chatgpt_plan_type": claim}})}}))
                info = sd.detect_codex(self.home, self.tiers)
                self.assertEqual((info["plan"], info["pool_class"]), (plan, pool))
                if plan == "unknown":
                    self.assertIn("'team' is not a tier", info["note"])

    def test_codex_note_never_echoes_control_characters(self):
        """F4: an escape sequence in the claim is shown escaped and cut to 40 characters."""
        (self.home / ".codex").mkdir()
        claim = "\x1b[31mred" + "x" * 80
        (self.home / ".codex" / "auth.json").write_text(json.dumps({"tokens": {"id_token": fake_jwt(
            {"https://api.openai.com/auth": {"chatgpt_plan_type": claim}})}}))
        note = sd.detect_codex(self.home, self.tiers)["note"]
        self.assertNotIn("\x1b", note)
        self.assertIn(repr(claim[:40]), note)
        self.assertNotIn("x" * 41, note)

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
        self.assertNotIn("87%", json.dumps(info["gemini"]), "quota percentages are not a plan signal")
        self.assertEqual((info["grok"]["plan"], info["grok"]["models_available"]), ("unknown", ["grok-4.7"]))

    def test_missing_listing_commands_are_unknown(self):
        info = sd.detect(self.home, run=lambda argv: None, tiers=self.tiers)
        self.assertEqual((info["gemini"]["confidence"], info["grok"]["confidence"]), ("none", "none"))

    def test_unexpected_shapes_are_unknown_not_a_crash(self):
        """M3: parseable files with the wrong shape report `unknown` and say which source was unusable."""
        shapes = [{"oauthAccount": "x"}, {"oauthAccount": [1]}, {"oauthAccount": None},
                  {"oauthAccount": {"organizationRateLimitTier": 5}},
                  {"oauthAccount": {"organizationType": ["claude_pro"], "organizationRateLimitTier": {}}},
                  [1, 2], "text", 7, {}]
        for shape in shapes:
            with self.subTest(shape=shape):
                (self.home / ".claude.json").write_text(json.dumps(shape))
                info = sd.detect(self.home, run=lambda argv: None, tiers=self.tiers)["claude"]
                self.assertEqual(info["plan"], "unknown")
                self.assertIn(".claude.json", info["note"])
        (self.home / ".claude.json").write_bytes(b"\xff\xfe not utf-8")
        self.assertEqual(sd.detect(self.home, run=lambda argv: None, tiers=self.tiers)["claude"]["plan"], "unknown")
        (self.home / ".codex").mkdir()
        for auth in ({"tokens": {"id_token": fake_jwt({"https://api.openai.com/auth": {"chatgpt_plan_type": 5}})}},
                     {"tokens": {"id_token": fake_jwt({"https://api.openai.com/auth": "plus"})}},
                     {"tokens": "x"}, [1]):
            with self.subTest(auth=auth):
                (self.home / ".codex" / "auth.json").write_text(json.dumps(auth))
                self.assertEqual(sd.detect(self.home, run=lambda argv: None, tiers=self.tiers)["codex"]["plan"],
                                 "unknown")

    def test_unreadable_file_is_unknown(self):
        path = self.home / ".claude.json"
        path.write_text(json.dumps({"oauthAccount": {"organizationRateLimitTier": "default_claude_max_20x"}}))
        os.chmod(path, 0)
        try:
            if os.access(path, os.R_OK):
                self.skipTest("running as a user that can read mode-0 files")
            self.assertEqual(sd.detect(self.home, run=lambda argv: None, tiers=self.tiers)["claude"]["plan"],
                             "unknown")
        finally:
            os.chmod(path, 0o600)

    def test_detect_command_exits_zero_on_a_malformed_file(self):
        (self.home / ".claude.json").write_text(json.dumps({"oauthAccount": "x"}))
        env = dict(os.environ, HOME=str(self.home), PATH="/usr/bin:/bin", OMNILANE_HOME=str(self.home / "o"))
        env.pop("CLAUDE_CONFIG_DIR", None)
        env.pop("CODEX_HOME", None)
        done = subprocess.run([sys.executable, str(REPO / "scripts" / "lib" / "subscription_detect.py"), "detect"],
                              env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("claude: plan=unknown", done.stdout)
        self.assertNotIn("Traceback", done.stderr)

    def test_config_dir_variables_are_honoured(self):
        alt = self.home / "alt"
        (alt / "codex").mkdir(parents=True)
        (alt / ".claude.json").write_text(json.dumps({"oauthAccount": {
            "organizationRateLimitTier": "default_claude_max_5x"}}))
        (alt / "codex" / "auth.json").write_text(json.dumps({"tokens": {"id_token": fake_jwt(
            {"https://api.openai.com/auth": {"chatgpt_plan_type": "plus"}})}}))
        env = {"CLAUDE_CONFIG_DIR": str(alt), "CODEX_HOME": str(alt / "codex")}
        info = sd.detect(self.home, run=lambda argv: None, tiers=self.tiers, env=env)
        self.assertEqual((info["claude"]["plan"], info["codex"]["plan"]), ("max_5x", "plus"))
        self.assertIn("$CLAUDE_CONFIG_DIR", info["claude"]["source"])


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
        self.assertEqual(eff["codex"]["overrides_detected"], "plus")
        self.assertNotIn("overrides_detected", sd.effective(detected, {"codex": "plus"}, tiers)["codex"])

    def write_store(self, declared):
        path = sd.store_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"schema_version": 1, "declared": declared}))

    def run_plan(self, *args, home=None):
        env = dict(self.env, HOME=str(home or Path(self.tmp.name)), PATH="/usr/bin:/bin")
        return subprocess.run([sys.executable, str(REPO / "scripts" / "lib" / "subscription_detect.py"), "plan", *args],
                              env=env, capture_output=True, text=True, timeout=180)

    def test_hostile_declared_value_never_reaches_the_generated_file(self):
        """F1: the reviewer's reproduction; the loader applies the same rule as `set`."""
        hostile = "none\nhard-judgment: codex gpt-6.2-sol low | off # injected"
        self.write_store({"codex": hostile, "grok": "premium", "claude": 7})
        with unittest.mock.patch("sys.stderr", new_callable=io.StringIO) as err:
            self.assertEqual(sd.load_declared(), {"grok": "premium"})
        self.assertIn("ignoring the declared codex tier", err.getvalue())
        self.assertIn("ignoring the declared claude tier", err.getvalue())
        done = self.run_plan("--apply")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("injected", done.stdout)
        self.assertNotIn("\nhard-judgment: codex", done.stdout)
        tiers_line = [l for l in done.stdout.splitlines() if l.startswith("# Tiers:")]
        self.assertEqual(len(tiers_line), 1)
        self.assertIn("grok=premium", tiers_line[0])
        local = sd.omnilane_home() / "routing.local.yaml"
        self.assertTrue(not local.exists() or "injected" not in local.read_text())

    def test_set_rejects_a_value_that_is_not_a_tier_name(self):
        with unittest.mock.patch("sys.stderr", new_callable=io.StringIO):
            for bad in ("codex=pro_100\nhard-judgment: x", "codex=Pro", "codex=pro-100", "grok=premium\x1b[2J"):
                with self.subTest(bad=bad):
                    self.assertEqual(sd.main(["set", bad]), 2)
        self.assertEqual(sd.load_declared(), {})

    def test_plan_says_when_a_declaration_overrides_detection(self):
        """F4: a declared tier that differs from the detected one is reported, not silent."""
        home = Path(self.tmp.name) / "user"
        (home / ".codex").mkdir(parents=True)
        (home / ".codex" / "auth.json").write_text(json.dumps({"tokens": {"id_token": fake_jwt(
            {"https://api.openai.com/auth": {"chatgpt_plan_type": "plus"}})}}))
        self.assertEqual(sd.main(["set", "codex=pro_500"]), 0)
        done = self.run_plan(home=home)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("note: codex: the declared tier pro_500 overrides the detected tier plus", done.stdout)
        data = json.loads(self.run_plan("--json", home=home).stdout)
        self.assertEqual(data["declared_overrides_detected"], {"codex": {"declared": "pro_500", "detected": "plus"}})

    def test_keep_with_an_uncallable_head_says_so(self):
        """Codex only: consult's shipped Claude head is uncallable and no row may replace it."""
        self.assertEqual(sd.main(["set", "claude=none", "codex=pro_500", "gemini=none", "grok=none"]), 0)
        done = self.run_plan()
        self.assertEqual(done.returncode, 0, done.stderr)
        summary = done.stdout.split("\n--- local lines")[0]
        consult = [l for l in summary.splitlines() if l.startswith("consult:")]
        self.assertEqual(len(consult), 1, done.stdout)
        self.assertTrue(consult[0].startswith("consult: keep (head not callable; no row may replace it) head=claude "),
                        consult[0])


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

    def test_capped_fable_never_heads_a_high_volume_lane_and_says_so_elsewhere(self):
        tiers = self.tiers
        declared = {"claude": "ultra", "codex": "pro_100", "gemini": "ultra", "grok": "premium"}
        profile = sp.Profile(sd.effective({}, declared, tiers), tiers)
        fable = ("claude", "claude-fable-5-2", "xhigh")
        self.assertEqual(profile.pool(fable), "small")
        for lane in sp.HIGH_VOLUME:
            self.assertFalse(profile.may_head(lane, fable)[0], lane)
        ok, why = profile.may_head("hard-judgment", fable)
        self.assertTrue(ok)
        self.assertIn("capped model", why)
        # Exercise the capped-head explanation independently of the shipped Opus head.
        with tempfile.TemporaryDirectory() as tmp:
            routing = Path(tmp) / "routing.yaml"
            routing.write_text("hard-judgment: claude claude-fable-5-2 xhigh\n"
                               "hardest-coding: claude claude-opus-5-6 high\n")
            plan = {i["lane"]: i for i in sp.plan_lanes(profile, routing,
                                                        REPO / "config" / "aa-model-policy.json", EXTRACT)}
        self.assertEqual(plan["hard-judgment"]["head"], list(fable))
        self.assertIn("capped model (counted as a small pool)", plan["hard-judgment"]["reason"])
        self.assertNotIn("capped", plan["hardest-coding"]["reason"])


class UnknownPlansKeepTheShippedTable(unittest.TestCase):
    """M1: an unknown plan is planned as the shipped top tier, never as a degraded table."""

    @classmethod
    def setUpClass(cls):
        cls.tiers = sd.load_tiers()
        cls.shipped = {lane: rows[0] for lane, (rows, _, _) in sp.parse_routing(REPO / "routing.yaml").items()}

    def plan_for(self, detected, declared=None):
        eff = sd.effective(detected, declared or {}, self.tiers)
        profile = sp.Profile(eff, self.tiers)
        return profile, {i["lane"]: i for i in sp.plan_lanes(profile, REPO / "routing.yaml",
                                                            REPO / "config" / "aa-model-policy.json", EXTRACT)}

    def unknown(self):
        return {"plan": "unknown", "pool_class": "unknown", "models_available": [], "confidence": "none"}

    def test_nothing_detected_nothing_declared_changes_nothing(self):
        _, plan = self.plan_for({v: self.unknown() for v in sd.VENDORS})
        self.assertEqual(len(plan), 11)
        self.assertEqual([lane for lane, item in plan.items() if item["override"]], [])

    def test_claude_known_and_codex_unknown_claim_only_moves_consult_off_largest_pool(self):
        """The reviewer's case: Claude `ultra`; Codex id_token names a plan type the shipped data has no tier for."""
        home = Path(tempfile.mkdtemp(prefix="omnilane-subscription-m1-"))
        try:
            (home / ".claude.json").write_text(json.dumps({"oauthAccount": {
                "organizationRateLimitTier": "default_claude_max_20x"}}))
            (home / ".codex").mkdir()
            (home / ".codex" / "auth.json").write_text(json.dumps({"tokens": {"id_token": fake_jwt(
                {"https://api.openai.com/auth": {"chatgpt_plan_type": "team"}})}}))
            detected = sd.detect(home, run=lambda argv: None, tiers=self.tiers)
        finally:
            for child in sorted(home.rglob("*"), reverse=True):
                child.unlink() if child.is_file() else child.rmdir()
            home.rmdir()
        self.assertEqual((detected["claude"]["plan"], detected["codex"]["plan"]), ("ultra", "unknown"))
        profile, plan = self.plan_for(detected)
        self.assertIn("codex", profile.assumed)
        self.assertEqual(profile.largest, {"claude"})
        consult = plan.pop("consult")
        self.assertTrue(consult["override"])
        self.assertEqual(consult["head"], ["codex", "gpt-6.3-astra", "xhigh"])
        for lane, item in plan.items():
            self.assertFalse(item["override"], lane)
            self.assertEqual(tuple(item["head"]), self.shipped[lane], lane)

    def test_one_vendor_unknown_others_known_keeps_that_vendors_heads(self):
        for unknown_vendor in sd.VENDORS:
            declared = {v: t for v, t in {"claude": "ultra", "codex": "plus", "gemini": "pro"}.items()
                        if v != unknown_vendor}
            detected = {v: self.unknown() for v in sd.VENDORS}
            with self.subTest(unknown=unknown_vendor):
                _, plan = self.plan_for(detected, declared)
                self.assertEqual(len(plan), 11)
                kept = [lane for lane in plan if self.shipped[lane][0] == unknown_vendor]
                for lane in kept:
                    self.assertEqual(tuple(plan[lane]["head"]), self.shipped[lane], lane)
                    self.assertFalse(plan[lane]["override"], lane)

    def test_all_known_but_one_unknown_at_top_tiers_changes_nothing(self):
        for unknown_vendor in sd.VENDORS:
            declared = {v: t for v, t in self.tiers["default_assumes"].items()
                        if v != unknown_vendor and self.tiers["vendors"][v]["tiers"]}
            with self.subTest(unknown=unknown_vendor):
                _, plan = self.plan_for({v: self.unknown() for v in sd.VENDORS}, declared)
                self.assertEqual([lane for lane, i in plan.items() if i["override"]], [])


HAND_WRITTEN = """# my own routing choices
hardest-coding: claude claude-opus-5-5 xhigh | codex gpt-6.2-astra xhigh
bulk-mechanical: claude claude-sonnet-5-5 medium
triage: claude claude-haiku-5-5 medium
hard-judgment: claude claude-opus-5-5 xhigh
consult: codex gpt-6.2-astra xhigh
ui-draft: claude claude-opus-5-5 high
long-context: claude claude-opus-5-5 high
fast-agentic: claude claude-sonnet-5-5 medium
coding-overflow: codex gpt-6.2-sol high
"""


def generated(lines):
    plan = [{"lane": lane, "override": True, "chain": [chain], "reason": "test"} for lane, chain in lines]
    return sp.render(plan, {"claude": {"plan": "ultra"}})


class Apply(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="omnilane-subscription-apply-")
        self.old = os.environ.get("OMNILANE_HOME")
        os.environ["OMNILANE_HOME"] = str(Path(self.tmp.name) / "home")
        self.local = Path(os.environ["OMNILANE_HOME"]) / "routing.local.yaml"
        self.local.parent.mkdir(parents=True)
        self.previous = generated([("triage", ["claude", "claude-haiku-5-5", "medium"])])
        self.local.write_text(self.previous)
        self.real_dry_run = sp.dry_run_lanes
        self.real_validate = sp.validate_candidate
        self.new = generated([("triage", ["claude", "claude-haiku-5-5", "high"])])

    def tearDown(self):
        sp.dry_run_lanes = self.real_dry_run
        sp.validate_candidate = self.real_validate
        if self.old is None:
            os.environ.pop("OMNILANE_HOME", None)
        else:
            os.environ["OMNILANE_HOME"] = self.old
        self.tmp.cleanup()

    def leftovers(self):
        return sorted(p.name for p in self.local.parent.glob(".routing.local.*"))

    def test_render_is_reproducible_and_marked(self):
        self.assertEqual(self.new, generated([("triage", ["claude", "claude-haiku-5-5", "high"])]))
        self.assertTrue(sp.is_generated(self.new))
        self.assertNotRegex(self.new, r"20\d\d-\d\d-\d\d")

    def test_failed_dry_run_restores_the_previous_file(self):
        sp.dry_run_lanes = lambda lanes, home=None: lanes[:1]
        self.assertEqual(sp.apply(self.new, ["triage"]), 1)
        self.assertEqual(self.local.read_text(), self.previous)
        self.assertEqual(self.leftovers(), [])

    def test_successful_apply_writes_and_keeps_a_backup(self):
        sp.dry_run_lanes = lambda lanes, home=None: []
        self.assertEqual(sp.apply(self.new, ["triage"]), 0)
        self.assertEqual(self.local.read_text(), self.new)
        self.assertEqual(stat.S_IMODE(self.local.stat().st_mode), 0o600)
        backups = list(self.local.parent.glob("routing.local.yaml.bak-*"))
        self.assertEqual([b.read_text() for b in backups], [self.previous])
        self.assertEqual(self.leftovers(), [])

    def test_hand_written_file_is_never_replaced(self):
        """M2: the reviewer's reproduction (a 9-lane hand file reduced to the plan's lanes)."""
        self.local.write_text(HAND_WRITTEN)
        sp.dry_run_lanes = lambda lanes, home=None: []
        sp.validate_candidate = lambda home, path: (True, [])
        four = generated([(lane, ["claude", "claude-opus-5-5", "high"])
                          for lane in ("hardest-coding", "bulk-mechanical", "triage", "fast-agentic")])
        with unittest.mock.patch("sys.stderr", new_callable=io.StringIO) as err:
            self.assertEqual(sp.apply(four, ["hardest-coding", "bulk-mechanical", "triage", "fast-agentic"]), 3)
        self.assertEqual(self.local.read_text(), HAND_WRITTEN)
        self.assertEqual(list(self.local.parent.glob("routing.local.yaml.bak-*")), [])
        self.assertIn("by hand", err.getvalue())
        self.assertIn("fast-agentic: claude claude-opus-5-5 high", err.getvalue())

    def test_hand_written_file_with_nothing_to_write_is_left_alone_and_exits_zero(self):
        self.local.write_text(HAND_WRITTEN)
        sp.validate_candidate = lambda home, path: self.fail("nothing to validate when no lane changes")
        with unittest.mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            self.assertEqual(sp.apply(generated([]), []), 0)
        self.assertEqual(self.local.read_text(), HAND_WRITTEN)
        self.assertEqual(list(self.local.parent.glob("routing.local.yaml.bak-*")), [])
        self.assertEqual(self.leftovers(), [])
        self.assertIn("written by hand) is left as it is", out.getvalue())

    def test_symlinked_local_file_is_never_replaced(self):
        """F2: --apply refuses a symbolic link instead of replacing it with a regular file."""
        target = self.local.parent / "elsewhere.yaml"
        self.local.rename(target)
        self.local.symlink_to(target)
        sp.validate_candidate = lambda home, path: self.fail("must refuse before validating")
        with unittest.mock.patch("sys.stderr", new_callable=io.StringIO) as err:
            self.assertEqual(sp.apply(self.new, ["triage"]), 3)
        self.assertTrue(self.local.is_symlink())
        self.assertEqual(target.read_text(), self.previous)
        self.assertEqual(list(self.local.parent.glob("routing.local.yaml.bak-*")), [])
        self.assertEqual(self.leftovers(), [])
        self.assertIn("symbolic link", err.getvalue())

    def test_generated_file_edited_by_hand_is_never_replaced(self):
        self.local.write_text(self.previous.replace("medium", "low"))
        sp.validate_candidate = lambda home, path: (True, [])
        self.assertEqual(sp.apply(self.new, ["triage"]), 3)
        self.assertEqual(self.local.read_text(), self.previous.replace("medium", "low"))

    def test_table_that_does_not_validate_is_never_written(self):
        """M4: the real `dispatch.sh --validate` rejects the candidate before anything is published."""
        bad = generated([("triage", ["claude", "claude-haiku-5-5"])])  # two fields: invalid
        sp.dry_run_lanes = lambda lanes, home=None: self.fail("dry-run must not run after a failed validate")
        with unittest.mock.patch("sys.stderr", new_callable=io.StringIO) as err:
            self.assertEqual(sp.apply(bad, ["triage"]), 1)
        self.assertEqual(self.local.read_text(), self.previous)
        self.assertIn("FAIL triage", err.getvalue())
        self.assertEqual(self.leftovers(), [])
        self.assertEqual(list(self.local.parent.glob("routing.local.yaml.bak-*")), [])

    def test_real_validate_accepts_a_valid_candidate(self):
        ok, problems = sp.validate_candidate(self.local.parent, self.local)
        self.assertTrue(ok, problems)

    def test_nothing_to_write_leaves_no_file(self):
        self.local.unlink()
        self.assertEqual(sp.apply(sp.render([], {}), []), 0)
        self.assertFalse(self.local.exists())

    def test_plan_without_apply_writes_nothing(self):
        env = dict(os.environ, HOME=str(Path(self.tmp.name)), PATH="/usr/bin:/bin")
        done = subprocess.run([sys.executable, str(REPO / "scripts" / "lib" / "subscription_detect.py"), "plan"],
                              env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("not written; add --apply", done.stdout)
        self.assertEqual(self.local.read_text(), self.previous)

    def test_extract_flag_without_a_value_is_a_usage_error(self):
        with unittest.mock.patch("sys.stderr", new_callable=io.StringIO):
            self.assertEqual(sp.main(["--extract"]), 2)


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
