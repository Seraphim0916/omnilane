"""--validate and `configure set` reject model names the AA registry cannot match."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from offline_env import isolated_environment


ROOT = Path(__file__).resolve().parents[1]


class ValidateUnknownModelTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="omnilane-validate-model-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.env, violations = isolated_environment(self.root / "isolated", os.environ["PATH"])
        self.addCleanup(lambda: self.assertFalse(violations.exists()))
        self.home = self.root / "home"
        self.home.mkdir()
        self.routing = self.home / "routing.local.yaml"
        self.env["OMNILANE_HOME"] = str(self.home)
        self.bash = str(Path(self.env["OMNILANE_TEST_UTIL_PATH"]) / "bash")

    def run_script(self, script, *args):
        return subprocess.run([self.bash, str(ROOT / "scripts" / script), *args],
                              cwd=self.root, env=self.env, text=True,
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=30)

    def test_shipped_table_has_no_unknown_model(self):
        result = self.run_script("dispatch.sh", "--validate")
        self.assertNotIn("unknown-model=", result.stdout + result.stderr)
        self.assertNotIn("aa-registry", result.stdout + result.stderr)

    def test_unknown_model_fails_validate(self):
        self.routing.write_text("triage: claude claude-composer-2-5 high\n")
        result = self.run_script("dispatch.sh", "--validate")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("FAIL triage candidate=1 unknown-model=claude/claude-composer-2-5\n", result.stdout)

    def test_unknown_model_later_in_chain_fails(self):
        self.routing.write_text(
            "hardest-coding: claude claude-opus-5-5 xhigh | codex gpt-6.9-nope high\n")
        result = self.run_script("dispatch.sh", "--validate")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("FAIL hardest-coding candidate=2 unknown-model=codex/gpt-6.9-nope\n", result.stdout)

    def test_known_models_and_non_registry_vendors_still_pass_lint(self):
        self.routing.write_text(
            "triage: claude claude-haiku-5-5 high | gemini gemini-4-hydrogen-medium -\n"
            "live-search: kimi any-model-name high | off\n")
        result = self.run_script("dispatch.sh", "--validate")
        self.assertNotIn("unknown-model=", result.stdout)
        self.assertNotIn("FAIL triage", result.stdout)
        self.assertNotIn("FAIL live-search", result.stdout)

    def test_configure_set_rejects_unknown_model_without_writing(self):
        self.routing.write_text("# note\n")
        before = self.routing.read_text()
        result = self.run_script("configure.sh", "set", "triage", "claude claude-nonexistent-9 high")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        lines = result.stderr.splitlines()
        self.assertEqual(lines[0],
                         "omnilane: rejected — FAIL triage candidate=1 unknown-model=claude/claude-nonexistent-9")
        self.assertTrue(lines[1].startswith("HINT triage use a full claude model selector"), result.stderr)
        self.assertEqual(len(lines), 2, result.stderr)
        self.assertEqual(self.routing.read_text(), before)

    def test_unknown_model_hint_names_closest_selectors_and_where_to_look(self):
        self.routing.write_text("triage: claude sonnet high\n")
        result = self.run_script("dispatch.sh", "--validate")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("FAIL triage candidate=1 unknown-model=claude/sonnet\n", result.stdout)
        hint = [line for line in result.stdout.splitlines() if line.startswith("HINT triage ")]
        self.assertEqual(len(hint), 1, result.stdout)
        self.assertIn("(closest: claude-sonnet-5-5,", hint[0])
        self.assertIn("omnilane list --defaults", hint[0])

    def test_catalog_aliases_are_rejected_like_dispatch_does(self):
        # Catalog aliases are not selectors: dispatch refuses them (unknown-model-name).
        for spec, model in (("claude opus high", "claude/opus"),
                            ("grok grok-4.3-official -", "grok/grok-4.3-official")):
            with self.subTest(spec=spec):
                self.routing.write_text(f"triage: {spec}\n")
                result = self.run_script("dispatch.sh", "--validate")
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn(f"FAIL triage candidate=1 unknown-model={model}\n", result.stdout)

    def test_bare_model_field_without_selector_is_rejected(self):
        # Dispatch matches runtime_model / candidate_model_ids only, e.g. gemini-4-neon-high.
        self.routing.write_text("ui-draft: gemini gemini-4-neon -\n")
        result = self.run_script("dispatch.sh", "--validate")
        self.assertIn("FAIL ui-draft candidate=1 unknown-model=gemini/gemini-4-neon\n", result.stdout)
        self.routing.write_text("ui-draft: gemini gemini-4-neon-high -\n")
        result = self.run_script("dispatch.sh", "--validate")
        self.assertNotIn("unknown-model=", result.stdout)

    def test_unreadable_registry_fails_validation(self):
        self.env["OMNILANE_AA_POLICY_FILE"] = str(self.root / "missing-registry.json")
        result = self.run_script("dispatch.sh", "--validate")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("FAIL aa-registry unreadable\n", result.stdout)

    def test_interactive_menu_reasks_instead_of_writing_an_alias(self):
        lanes = [line.split(":", 1)[0] for line in self.run_script("dispatch.sh", "--list").stdout.splitlines()
                 if line[:1].isalpha() and not line.startswith(("option.", "consult:"))]
        triage = lanes.index("triage") + 1
        # claude (2) -> "sonnet" (5) -> high (3), then a blank lane ends the menu.
        result = subprocess.run([self.bash, str(ROOT / "scripts" / "configure.sh")],
                                cwd=self.root, env=self.env, text=True,
                                input=f"{triage}\n2\n5\n3\n\n", capture_output=True, timeout=60)
        self.assertIn("'claude sonnet' is not a model selector in the AA registry", result.stdout)
        self.assertIn("closest: claude-sonnet-5-5", result.stdout)
        self.assertFalse(self.routing.exists() and "sonnet" in self.routing.read_text())

    def test_configure_set_accepts_known_model(self):
        result = self.run_script("configure.sh", "set", "triage", "claude claude-haiku-5-5 high")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("triage: claude claude-haiku-5-5 high", self.routing.read_text())


if __name__ == "__main__":
    unittest.main()
