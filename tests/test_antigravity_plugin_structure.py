"""Offline source and distribution contract for the Antigravity plugin."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import offline_env  # Activate suite isolation for direct file execution.


ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "scripts/build-antigravity-plugin.py"
SKILL = Path("skills/omnilane")
TWO_LEGACY_FILES = ("commands/route.md", "commands/route-jobs.md")


class AntigravityPluginStructureTests(unittest.TestCase):
    def setUp(self):
        box = TemporaryDirectory(prefix="omnilane-agy-test-")
        self.addCleanup(box.cleanup)
        self.output = Path(box.name) / "antigravity"

    def build(self, output=None):
        return subprocess.run([sys.executable, "-B", str(BUILDER), str(output or self.output)],
                              cwd=self.output.parent, capture_output=True, text=True, check=False)

    def set_up_plugin(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_manifest_and_isolated_root(self):
        self.set_up_plugin()
        manifest = json.loads((self.output / "plugin.json").read_text(encoding="utf-8"))
        self.assertRegex(manifest["name"], r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
        self.assertEqual(manifest["name"], SKILL.name)
        self.assertEqual(manifest["version"], (ROOT / "VERSION").read_text().strip())
        self.assertTrue(manifest["description"].strip())
        for path in ("AGENTS.md", "GEMINI.md", "commands", "hooks", "hooks.json",
                     ".git", ".claude-plugin", "routing.local.yaml", "local.sh"):
            self.assertFalse((self.output / path).exists(), path)

    def test_skill_budget_counts_utf8_body_and_links_resolve_in_bundle(self):
        self.set_up_plugin()
        skill_dir = self.output / SKILL
        entry = skill_dir / "SKILL.md"
        match = re.fullmatch(rb"---\n(.*?)\n---\n(.*)", entry.read_bytes(), re.S)
        self.assertIsNotNone(match, "missing skill frontmatter")
        meta, body = match.groups()
        fields = dict(line.split(": ", 1) for line in meta.decode("utf-8").splitlines())
        self.assertEqual(fields["name"], SKILL.name)
        self.assertTrue(1 <= len(fields["description"].strip("'\"")) <= 1024)
        # Google's validator documents a 24 KB body; count bytes, not lines.
        self.assertLessEqual(len(body), 24_000)

        references = sorted((skill_dir / "references").glob("*.md"))
        self.assertTrue(references)
        entry_text = entry.read_text(encoding="utf-8")
        for ref in references:
            self.assertIn(f"]({ref.relative_to(skill_dir).as_posix()})", entry_text)
        for markdown in [entry, *references]:
            text = markdown.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^()\s]+\.md(?:#[^()]*)?)\)", text):
                if "://" in link:
                    continue
                resolved = (markdown.parent / link.split("#")[0]).resolve()
                self.assertTrue(resolved.is_relative_to(self.output.resolve()), link)
                self.assertTrue(resolved.is_file(), link)

    def test_runtime_and_claude_source_remain_available(self):
        self.set_up_plugin()
        for name in TWO_LEGACY_FILES:
            self.assertTrue((ROOT / name).is_file())
        hooks = json.loads((ROOT / "hooks/hooks.json").read_text(encoding="utf-8"))
        self.assertIn("SessionStart", hooks["hooks"])
        self.assertIn("UserPromptSubmit", hooks["hooks"])
        for rel in ("routing.yaml", "config/aa-model-policy.json",
                    "config/transport-compatibility.json", "scripts/dispatch.sh"):
            self.assertEqual((self.output / rel).read_bytes(), (ROOT / rel).read_bytes())
        cli = self.output / "bin/omnilane"
        self.assertTrue(os.access(cli, os.X_OK))
        result = subprocess.run([str(cli), "list"], cwd=self.output.parent, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("hardest-coding", result.stdout)

    def test_build_is_repeatable_and_refuses_nonempty_output(self):
        self.set_up_plugin()
        other = self.output.parent / "second"
        self.assertEqual(self.build(other).returncode, 0)

        def manifest(root):
            return {p.relative_to(root).as_posix():
                    (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mode & 0o777)
                    for p in root.rglob("*") if p.is_file()}

        expected = manifest(self.output)
        self.assertEqual(expected, manifest(other))
        self.assertNotEqual(self.build().returncode, 0)
        self.assertEqual(expected, manifest(self.output))


if __name__ == "__main__":
    unittest.main()
