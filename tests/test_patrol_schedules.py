"""Deterministic interleavings over real native records, without spawning agents."""
import offline_env  # Apply the direct test isolation contract.
import contextlib
import io
import json
import os
import random
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

import test_cov_native as jobs
import test_probe_claude_retry as probes


class Patrol(unittest.TestCase):
    @contextlib.contextmanager
    def job(self):
        fixture = jobs.JobCommandTests()
        try:
            fixture.setUp()
            yield fixture
        finally:
            fixture.doCleanups()

    def test_callbacks(self):
        for seed in range(256):
            with self.subTest(seed=seed), self.job() as f:
                rng = random.Random(seed)
                if seed % 2:
                    f.edit_state(created="2000-01-01T00:00:00Z")
                initial = "expired" if seed % 2 else "pending"
                self.assertEqual(f.run_job("list-state")[1].strip(), initial)
                done = str(f.write_json("done.json", f.completion()))
                stale = str(f.write_json("old.json", f.completion(job_id="20261001-120000-9-9")))
                events = ["status", "stale", "complete-native", "complete-native", "cancel", "cancel"]
                rng.shuffle(events)
                terminal = None
                record = f.job / "native.json"
                for event in events:
                    before = record.read_bytes()
                    if event == "status":
                        f.run_job(event)
                        self.assertEqual(before, record.read_bytes())
                    else:
                        action = "complete-native" if event == "stale" else event
                        path = stale if event == "stale" else done if event == "complete-native" else None
                        if terminal or event == "stale":
                            with self.assertRaises(ValueError):
                                f.run_job(action, input=path)
                            self.assertEqual(before, record.read_bytes())
                        else:
                            f.run_job(action, input=path)
                            terminal = "completed" if action == "complete-native" else "cancelled"
                    self.assertEqual(json.loads(record.read_bytes())["state"], terminal or "pending")

    def test_contended_publish(self):
        for _ in range(12):
            with self.job() as f, ThreadPoolExecutor(2) as pool, contextlib.redirect_stdout(io.StringIO()):
                barrier = Barrier(2)
                done = str(f.write_json("done.json", f.completion()))

                def publish(action):
                    barrier.wait(timeout=3)
                    try:
                        jobs.native.job_command(f.job_args(action, input=done if action != "cancel" else None))
                    except ValueError as exc:
                        self.assertIn("already terminal", str(exc))
                        return None
                    return "cancelled" if action == "cancel" else "completed"

                winners = [s for s in pool.map(publish, ["cancel", "complete-native"]) if s]
                self.assertEqual(winners, [json.loads((f.job / "native.json").read_text())["state"]])

    def test_retry_reentry(self):
        # The extra answer retry belongs to a row within a sweep, not to the wording.
        p = probes.ClaudeRetryTests()
        self.addCleanup(p.doCleanups)
        p.setUp()
        name = p.first["name"]
        args = dict(root=p.root, vendor="claude", expected_token=probes.TOKEN)
        def fake(row, argv, **kwargs):
            p.calls.append(row)
            # Test retry policy independently of model response parsing.
            if len(p.calls)-start == 2:
                return {"verdict": "pass"}
            evidence = p.root / "evidence"
            evidence.mkdir(exist_ok=True)
            for suffix in ("stdout", "stderr"):
                (evidence / f"{row}.{suffix}").write_text("")
            return {"verdict": "fail", "verdict_reason": "missing-expected-token",
                    "exit_code": 0, "timed_out": False}
        with patch.object(probes.probe_sweep.probe_module, "probe", fake):
            for seed in range(32):
                used = set()
                start = len(p.calls)
                for turn in range(1, random.Random(seed).randint(3, 7)):
                    probes.probe_failure.probe_with_answer_retry(
                        "claude", name, ["fixture", str(seed), str(turn)], args, used, p.lines.append)
                    self.assertEqual(len(p.calls)-start, turn+1, (seed, turn))

    def test_depth(self):
        with tempfile.TemporaryDirectory() as root:
            for depth in (1, 2, 7, 999999999):
                result = subprocess.run(
                    ["/bin/bash", "-c", "source scripts/lib/common.sh && depth_guard"],
                    cwd=jobs.ROOT, env=dict(HOME=root, PATH="/usr/bin:/bin", OMNILANE_DEPTH=str(depth)),
                    capture_output=True, timeout=3)
                self.assertEqual(result.returncode, 86)
                self.assertIn(b"refusing nested dispatch", result.stderr)

    def test_cloud_move_busy(self):
        with self.job() as f:
            source = f.base / "CloudDocs"
            source.mkdir()
            with self.assertRaises(OSError):
                os.rename(source, f.job)
            before = (f.job / "native.json").read_bytes()
            with patch.object(jobs.native.os, "replace", side_effect=BlockingIOError(11, "busy")):
                with self.assertRaises(BlockingIOError):
                    f.run_job("cancel")
            self.assertEqual((f.job / "native.json").read_bytes(), before)
            self.assertEqual(f.run_job("cancel")[0], 0)
