"""`omnilane list` marks lanes read from routing.local.yaml and honours --defaults."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from offline_env import isolated_environment


ROOT = Path(__file__).resolve().parents[1]


def lane_line(output, lane):
    for line in output.splitlines():
        if line.startswith(lane + ":"):
            return line
    return None


class ListLocalMarkerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="omnilane-list-marker-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.env, violations = isolated_environment(self.root / "isolated", os.environ["PATH"])
        self.addCleanup(lambda: self.assertFalse(violations.exists()))
        self.home = self.root / "home"
        self.home.mkdir()
        self.routing = self.home / "routing.local.yaml"
        self.env["OMNILANE_HOME"] = str(self.home)
        self.bash = str(Path(self.env["OMNILANE_TEST_UTIL_PATH"]) / "bash")

    def omnilane(self, *args):
        result = subprocess.run([self.bash, str(ROOT / "bin" / "omnilane"), *args],
                                cwd=self.root, env=self.env, text=True,
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        return result

    def test_no_marker_without_local_lines(self):
        shipped = self.omnilane("list")
        self.assertEqual(shipped.returncode, 0, shipped.stderr)
        self.assertNotIn("# local", shipped.stdout)
        self.routing.write_text("# comments only\n\n")
        commented = self.omnilane("list")
        self.assertEqual(commented.stdout, shipped.stdout)

    def test_overridden_lane_is_marked_and_others_unchanged(self):
        before = self.omnilane("list").stdout
        self.routing.write_text("triage: off\n")
        after = self.omnilane("list")
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertRegex(lane_line(after.stdout, "triage"), r"^triage:\s+off\s+# local$")
        for line in before.splitlines():
            match = re.match(r"^([a-z][a-z0-9-]*):", line)
            if match and match.group(1) != "triage":
                self.assertIn(line, after.stdout.splitlines())

    def test_defaults_flag_shows_shipped_head(self):
        shipped = self.omnilane("list").stdout
        self.routing.write_text("triage: off\n")
        defaults = self.omnilane("list", "--defaults")
        self.assertEqual(defaults.returncode, 0, defaults.stderr)
        self.assertEqual(defaults.stdout, shipped)
        self.assertNotIn("# local", defaults.stdout)

    def test_json_and_defaults_in_either_order(self):
        self.routing.write_text("triage: off\n")
        for args in (("list", "--json", "--defaults"), ("list", "--defaults", "--json")):
            with self.subTest(args=args):
                result = self.omnilane(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                payload = json.loads(result.stdout)
                self.assertTrue(payload["ok"])
                self.assertFalse(any("# local" in line for line in payload["lines"]))
        marked = json.loads(self.omnilane("list", "--json").stdout)
        self.assertTrue(any(line.startswith("triage:") and line.endswith("# local")
                            for line in marked["lines"]))

    def test_unknown_or_repeated_flags_are_usage_errors(self):
        for args in (("list", "--bogus"), ("list", "--defaults", "--defaults"),
                     ("list", "--json", "--json")):
            with self.subTest(args=args):
                self.assertEqual(self.omnilane(*args).returncode, 2)

    def test_configure_diff_ignores_marker(self):
        default_head = lane_line(self.omnilane("list").stdout, "triage")
        spec = default_head.split(":", 1)[1].split("#", 1)[0].strip()
        self.routing.write_text(f"triage: {spec}\n")
        same = self.omnilane("configure", "diff")
        self.assertEqual(same.returncode, 0, same.stderr)
        self.assertIn("effective table matches the defaults", same.stdout)
        self.routing.write_text("triage: off\n")
        changed = self.omnilane("configure", "diff")
        self.assertIn("local  > triage:", changed.stdout)


if __name__ == "__main__":
    unittest.main()
