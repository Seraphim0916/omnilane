"""Offline source and distribution contract for the Antigravity plugin."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import offline_env  # Activate suite isolation for direct file execution.


ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "scripts/build-antigravity-plugin.py"
RELEASE_FILES = ROOT / "scripts/antigravity-release-files.txt"
SKILL = Path("skills/omnilane")
TWO_LEGACY_FILES = ("commands/route.md", "commands/route-jobs.md")


class AntigravityPluginStructureTests(unittest.TestCase):
    def setUp(self):
        box = TemporaryDirectory(prefix="omnilane-agy-test-")
        self.addCleanup(box.cleanup)
        self.output = Path(box.name) / "antigravity"
        self.checkout = Path(box.name) / "source"
        self.checkout.mkdir()
        self.git("init", "-q")
        listed = [line for line in RELEASE_FILES.read_text(encoding="utf-8").splitlines()
                  if line and not line.startswith("#")]
        for relative in [*listed, str(BUILDER.relative_to(ROOT)), str(RELEASE_FILES.relative_to(ROOT))]:
            target = self.checkout / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, target)
        self.commit("release fixture")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.checkout, capture_output=True, check=True)

    def commit(self, summary):
        self.git("add", ".")
        self.git("-c", "user.name=Release Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", summary)

    def build(self, output=None):
        builder = self.checkout / BUILDER.relative_to(ROOT)
        return subprocess.run([sys.executable, "-B", str(builder), str(output or self.output)],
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

    def test_excludes_committed_and_untracked_paths_outside_the_release_list(self):
        tracked = self.checkout / "config/local-notes.txt"
        tracked.write_text("synthetic committed fixture\n", encoding="utf-8")
        self.commit("include an unrelated tracked file")
        local = self.checkout / "config/local-cache.txt"
        local.write_text("synthetic untracked fixture\n", encoding="utf-8")
        self.set_up_plugin()
        self.assertFalse((self.output / tracked.relative_to(self.checkout)).exists())
        self.assertFalse((self.output / local.relative_to(self.checkout)).exists())
        listed = {line for line in RELEASE_FILES.read_text(encoding="utf-8").splitlines()
                  if line and not line.startswith("#")}
        actual = {file.relative_to(self.output).as_posix()
                  for file in self.output.rglob("*") if file.is_file()}
        self.assertEqual(actual, listed | {"README.md"})

    def test_rejects_unstaged_and_staged_tracked_changes_before_writing(self):
        path = self.checkout / "local.sh.example"
        path.write_text("# synthetic local edit\n", encoding="utf-8")
        for staged in (False, True):
            with self.subTest(staged=staged):
                if staged:
                    self.git("add", "local.sh.example")
                result = self.build()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("tracked files have staged or unstaged changes", result.stderr)
                self.assertFalse(self.output.exists())

    def test_rejects_an_allowlisted_symlink_before_writing(self):
        path = self.checkout / "local.sh.example"
        path.unlink()
        path.symlink_to("VERSION")
        self.commit("replace a release file with a symlink")
        result = self.build()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not an ordinary committed file: local.sh.example", result.stderr)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
