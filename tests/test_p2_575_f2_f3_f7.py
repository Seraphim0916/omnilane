#!/usr/bin/env python3
"""Targeted tests for F2 (configure.sh atomic replace), F3 (Antigravity conv_id split), F7 (OMNILANE_AA_CALLER_FROM_PROCESS=0)."""

from __future__ import annotations

import offline_env  # Activate suite isolation before importing production modules.
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts" / "lib"))

import caller_identity  # noqa: E402
import refusal_evidence  # noqa: E402


class TestOmnilaneF2F3F7(unittest.TestCase):
    def test_f2_configure_unset_atomic_and_preserves_mode(self) -> None:
        cfg_text = (REPO / "scripts" / "configure.sh").read_text(encoding="utf-8")
        self.assertNotIn('cat "$tmp" 2>/dev/null > "$LOCAL_FILE"', cfg_text)
        self.assertIn('mv -f "$tmp" "$LOCAL_FILE"', cfg_text)
        self.assertIn('mv -f "$tmp_menu" "$LOCAL_FILE"', cfg_text)

        with tempfile.TemporaryDirectory() as td:
            home = pathlib.Path(td)
            om_dir = home / ".omnilane"
            om_dir.mkdir(parents=True)
            local_yaml = om_dir / "routing.local.yaml"
            local_yaml.write_text("fast-impl: gemini gemini-4-hydrogen medium\ncode-review: claude claude-sonnet-5-5 high\n", encoding="utf-8")
            os.chmod(local_yaml, 0o640)
            env = {**os.environ, "HOME": str(home), "OMNILANE_HOME": str(om_dir)}
            proc = subprocess.run(
                ["bash", str(REPO / "scripts" / "configure.sh"), "unset", "fast-impl"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertNotIn("fast-impl:", local_yaml.read_text(encoding="utf-8"))
            self.assertIn("code-review:", local_yaml.read_text(encoding="utf-8"))
            self.assertEqual(os.stat(local_yaml).st_mode & 0o777, 0o640)

    def test_f3_antigravity_missing_vs_non_uuid_diagnostics(self) -> None:
        with self.assertRaises(ValueError) as ctx_missing:
            caller_identity._read_antigravity_caller(
                pid=999,
                child=998,
                lookup=lambda _p: None,
                environment=lambda _p: {},
                current_environment={},
                antigravity_dir="/tmp/nonexistent-agy",
            )
        msg_missing = str(ctx_missing.exception)
        self.assertIn("missing", msg_missing)
        self.assertIn("subagent shell", msg_missing)

        with self.assertRaises(ValueError) as ctx_bad:
            caller_identity._read_antigravity_caller(
                pid=999,
                child=998,
                lookup=lambda _p: None,
                environment=lambda _p: {},
                current_environment={"ANTIGRAVITY_CONVERSATION_ID": "not-a-uuid"},
                antigravity_dir="/tmp/nonexistent-agy",
            )
        msg_bad = str(ctx_bad.exception)
        self.assertIn("not a valid UUID", msg_bad)
        self.assertIn("subagent shell", msg_bad)

    def test_f7_caller_from_process_disabled_hint(self) -> None:
        info = refusal_evidence.caller_guidance("caller identity from process is disabled")
        self.assertIn("OMNILANE_AA_CALLER_FROM_PROCESS=0", info["reason"])
        self.assertIn("OMNILANE_AA_CALLER_FROM_PROCESS", info["next_command"])
        self.assertNotIn("restart the vendor CLI", info["next_command"])

    def test_f7_subprocess_caller_from_process_disabled_not_redacted(self) -> None:
        env = dict(os.environ, OMNILANE_AA_CALLER_FROM_PROCESS="0")
        proc = subprocess.run(
            [sys.executable, "-B", str(REPO / "scripts/lib/caller_identity.py")],
            cwd=str(REPO),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        combined = proc.stdout + proc.stderr
        self.assertIn("caller identity from process is disabled", combined)
        info = refusal_evidence.caller_guidance(combined.strip())
        payload = json.dumps({
            "allowed": False,
            "failed_gate": "caller-identity",
            "reason": info["reason"],
            "next_command": info["next_command"],
        })
        human = subprocess.run(
            [sys.executable, "-B", str(REPO / "scripts/lib/refusal_evidence.py"), "--human-only"],
            cwd=str(REPO),
            input=payload,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(human.returncode, 0, human.stderr)
        human_out = human.stdout + human.stderr
        self.assertIn("OMNILANE_AA_CALLER_FROM_PROCESS", human_out)
        self.assertNotIn("[redacted]", human_out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
