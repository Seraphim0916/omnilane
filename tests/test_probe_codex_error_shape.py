"""Malformed Codex turn.failed errors must not crash probe parsing."""
import offline_env  # Activate suite isolation for direct file execution.

import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/lib"))
import probe


class CodexFailureShapeTests(unittest.TestCase):
    def test_non_object_turn_failed_errors_are_ignored(self):
        for error in ("malformed", ["malformed"], 17, None):
            with self.subTest(error=error):
                event = json.dumps({"type": "turn.failed", "error": error})
                self.assertEqual(probe.codex_failure(event), "")

    def test_later_object_error_supersedes_malformed_error(self):
        events = [
            {"type": "turn.failed", "error": "malformed"},
            {"type": "turn.failed", "error": {"message": "final failure"}},
        ]
        stream = "\n".join(json.dumps(event) for event in events)
        self.assertEqual(probe.codex_failure(stream), "; codex-event: final failure")


if __name__ == "__main__":
    unittest.main()
