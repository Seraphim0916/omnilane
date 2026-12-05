"""--validate and `configure` classify model names against the AA registry.

known: accepted. inexact (catalog alias or bare model that has an exact
selector): FAIL, not written. unregistered (e.g. a model released after the
registry snapshot): WARN, written, because a human operator can dispatch it.
"""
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

    def run_menu(self, answers):
        lanes = [line.split(":", 1)[0] for line in self.run_script("dispatch.sh", "--list").stdout.splitlines()
                 if line[:1].isalpha() and not line.startswith(("option.", "consult:"))]
        triage = lanes.index("triage") + 1
        return subprocess.run([self.bash, str(ROOT / "scripts" / "configure.sh")],
                              cwd=self.root, env=self.env, text=True,
                              input=f"{triage}\n{answers}", capture_output=True, timeout=60)

    def test_shipped_table_has_no_unknown_model(self):
        result = self.run_script("dispatch.sh", "--validate")
        out = result.stdout + result.stderr
        self.assertIn(result.returncode, (0, 4), out)
        for marker in ("inexact-model=", "unregistered-model=", "aa-registry"):
            self.assertNotIn(marker, out)

    def test_unregistered_model_warns_and_validate_passes(self):
        self.routing.write_text("triage: claude claude-composer-2-5 high\n")
        result = self.run_script("dispatch.sh", "--validate")
        self.assertNotEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("WARN triage candidate=1 unregistered-model=claude/claude-composer-2-5 "
                      "(model callers will be refused; a human operator can dispatch it)\n", result.stdout)
        self.assertNotIn("FAIL triage", result.stdout)

    def test_unregistered_model_later_in_chain_warns(self):
        self.routing.write_text(
            "hardest-coding: claude claude-opus-5-5 xhigh | codex gpt-6.9-nope high\n")
        result = self.run_script("dispatch.sh", "--validate")
        self.assertIn("WARN hardest-coding candidate=2 unregistered-model=codex/gpt-6.9-nope ", result.stdout)
        self.assertNotIn("FAIL hardest-coding", result.stdout)

    def test_typo_gets_the_closest_selector_hint(self):
        self.routing.write_text("triage: claude claude-sonet-5-5 high\n")
        result = self.run_script("dispatch.sh", "--validate")
        hint = [line for line in result.stdout.splitlines() if line.startswith("HINT triage ")]
        self.assertEqual(len(hint), 1, result.stdout)
        self.assertIn("if this is a typo, the closest claude model selectors are: claude-sonnet-5-5", hint[0])
        self.assertIn("omnilane list --defaults", hint[0])
        self.assertNotIn("refused at dispatch", result.stdout)

    def test_known_models_and_non_registry_vendors_still_pass_lint(self):
        self.routing.write_text(
            "triage: claude claude-haiku-5-5 high | gemini gemini-4-hydrogen-medium -\n"
            "live-search: kimi any-model-name high | off\n")
        result = self.run_script("dispatch.sh", "--validate")
        for marker in ("inexact-model=", "unregistered-model=", "FAIL triage", "FAIL live-search"):
            self.assertNotIn(marker, result.stdout)

    def test_configure_set_writes_unregistered_model_with_a_warning(self):
        self.routing.write_text("# note\n")
        result = self.run_script("configure.sh", "set", "triage", "claude claude-opus-6 high")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("triage: claude claude-opus-6 high", self.routing.read_text())
        self.assertIn("omnilane: WARN triage candidate=1 unregistered-model=claude/claude-opus-6 ", result.stderr)

    def test_configure_set_refuses_inexact_model_without_writing(self):
        self.routing.write_text("# note\n")
        before = self.routing.read_text()
        result = self.run_script("configure.sh", "set", "triage", "claude sonnet high")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        lines = result.stderr.splitlines()
        self.assertEqual(lines[0], "omnilane: rejected — FAIL triage candidate=1 inexact-model=claude/sonnet")
        self.assertTrue(lines[1].startswith("HINT triage use the full claude model selector (closest: claude-sonnet-5-5"),
                        result.stderr)
        self.assertIn("; refused for model callers; a human operator can dispatch it with --operator-asserted-human",
                      lines[1])
        self.assertEqual(self.routing.read_text(), before)

    def test_catalog_aliases_and_bare_models_fail(self):
        # An exact selector exists for these, so validate refuses them; model
        # callers are refused them at dispatch, a human operator is not.
        for spec, model in (("claude opus high", "claude/opus"),
                            ("grok grok-4.3-official -", "grok/grok-4.3-official"),
                            ("gemini gemini-4-neon -", "gemini/gemini-4-neon")):
            with self.subTest(spec=spec):
                self.routing.write_text(f"triage: {spec}\n")
                result = self.run_script("dispatch.sh", "--validate")
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn(f"FAIL triage candidate=1 inexact-model={model}\n", result.stdout)
        self.routing.write_text("ui-draft: gemini gemini-4-neon-high -\n")
        result = self.run_script("dispatch.sh", "--validate")
        self.assertNotIn("-model=", result.stdout)

    def test_unreadable_registry_fails_validation(self):
        self.env["OMNILANE_AA_POLICY_FILE"] = str(self.root / "missing-registry.json")
        result = self.run_script("dispatch.sh", "--validate")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("FAIL aa-registry unreadable\n", result.stdout)

    def test_interactive_menu_reasks_instead_of_writing_an_alias(self):
        # claude (2) -> "sonnet" (5) -> high (3), then a blank lane ends the menu.
        result = self.run_menu("2\n5\n3\n\n")
        self.assertIn("'claude sonnet' is an alias or a bare model", result.stdout)
        self.assertIn("closest: claude-sonnet-5-5", result.stdout)
        self.assertFalse(self.routing.exists() and "sonnet" in self.routing.read_text())

    def test_interactive_menu_confirms_an_unregistered_model_once(self):
        # claude (2) -> custom "c" -> claude-opus-6 -> high (3) -> confirm.
        for answer, written in (("y", True), ("n", False), ("", False)):
            with self.subTest(answer=answer):
                if self.routing.exists():
                    self.routing.unlink()
                result = self.run_menu(f"2\nc\nclaude-opus-6\n3\n{answer}\n\n")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                # `read -p` shows its prompt only on a terminal; one warning means one question.
                self.assertEqual(result.stdout.count("is not in the AA registry"), 1, result.stdout)
                self.assertIn("model callers will be refused it; a human operator can dispatch it", result.stdout)
                text = self.routing.read_text() if self.routing.exists() else ""
                self.assertEqual("triage: claude claude-opus-6 high" in text, written, text)

    def test_interactive_menu_confirm_at_end_of_input_is_no(self):
        result = self.run_menu("2\nc\nclaude-opus-6\n3\n")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.count("is not in the AA registry"), 1, result.stdout)
        self.assertFalse(self.routing.exists() and "claude-opus-6" in self.routing.read_text())

    def test_validate_takes_aa_policy_before_or_after(self):
        registry = self.root / "registry.json"
        registry.write_text((ROOT / "config" / "aa-model-policy.json").read_text())
        self.routing.write_text("triage: claude claude-opus-6 high\n")
        for args in (("--aa-policy", str(registry), "--validate"), ("--validate", "--aa-policy", str(registry))):
            with self.subTest(args=args):
                result = self.run_script("dispatch.sh", *args)
                self.assertNotEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("WARN triage candidate=1 unregistered-model=claude/claude-opus-6 ", result.stdout)
        result = self.run_script("dispatch.sh", "--validate", "--aa-policy", str(self.root / "missing.json"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("FAIL aa-registry unreadable\n", result.stdout)

    def test_configure_set_accepts_known_model(self):
        result = self.run_script("configure.sh", "set", "triage", "claude claude-haiku-5-5 high")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("triage: claude claude-haiku-5-5 high", self.routing.read_text())


if __name__ == "__main__":
    unittest.main()
