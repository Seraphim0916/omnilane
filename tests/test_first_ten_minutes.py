#!/usr/bin/env python3
"""What a new user meets first: missing tools, a second CLI, an incomplete package."""
import offline_env  # Activate suite isolation for direct file execution.
import fnmatch
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class FreshHost(unittest.TestCase):
    """An empty home and only the allowlisted utilities; no vendor CLI at all."""
    def setUp(self):
        base = tempfile.TemporaryDirectory()
        self.addCleanup(base.cleanup)
        self.root = Path(base.name)
        self.env, _ = offline_env.isolated_environment(self.root / "host", os.environ["PATH"])
        self.tools = self.root / "host/utilities"
        self.home = Path(self.env["HOME"]) / ".omnilane"

    def omnilane(self, *args, repo=ROOT):
        return subprocess.run(["/bin/bash", str(repo / "bin/omnilane"), *args], env=self.env, cwd=self.root,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    def add_cli(self, name, body="exit 0"):
        path = self.tools / name
        path.write_text(f"#!/bin/sh\n{body}\n")
        path.chmod(0o755)

    def without(self, *names):
        for name in names:
            (self.tools / name).unlink()


class PackageTests(FreshHost):
    """Run the files npm ships, not the checkout."""
    def test_packed_files_are_enough_for_the_offline_commands(self):
        entries = json.loads((ROOT / "package.json").read_text())["files"]
        packed = self.root / "package"
        excluded = [e[1:] for e in entries if e.startswith("!")]
        for entry in (e for e in entries if not e.startswith("!")):
            source = ROOT / entry
            self.assertTrue(source.exists(), f"package.json lists a missing file: {entry}")
            for path in ([source] if source.is_file() else source.rglob("*")):
                relative = path.relative_to(ROOT)
                if path.is_file() and not any(fnmatch.fnmatch(str(relative), "*" + e.lstrip("*")) for e in excluded):
                    (packed / relative).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, packed / relative)
        for command in (("subscription", "detect"), ("native-context", "--install"), ("doctor",), ("list",)):
            with self.subTest(command=command):
                result = self.omnilane(*command, repo=packed)
                self.assertNotIn("Traceback", result.stderr)
                self.assertNotIn("No such file", result.stderr)


if __name__ == "__main__":
    unittest.main()
