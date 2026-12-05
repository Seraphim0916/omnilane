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
        self.assertEqual(result.stderr,
                         "omnilane: rejected — FAIL triage candidate=1 unknown-model=claude/claude-nonexistent-9\n")
        self.assertEqual(self.routing.read_text(), before)

    def test_configure_set_accepts_known_model(self):
        result = self.run_script("configure.sh", "set", "triage", "claude claude-haiku-5-5 high")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("triage: claude claude-haiku-5-5 high", self.routing.read_text())


if __name__ == "__main__":
    unittest.main()
