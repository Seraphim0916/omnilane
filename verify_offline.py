#!/usr/bin/env python3
"""Run the fixed offline suite from any directory. Writes only to scratch."""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
start = time.monotonic()
with tempfile.TemporaryDirectory(prefix="patrol-") as tmp:
    env = dict(PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin", HOME=tmp,
               TMPDIR=tmp, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0",
               LC_ALL="en_US.UTF-8", TZ="Asia/Taipei")
    cmd = [sys.executable, "-B", "-m", "unittest", "-v",
           "test_cov_native.JobCommandTests", "test_patrol_schedules",
           "test_grok_dispatch_confirmation.GrokRunnerTests.test_an_error_without_text_counts_as_no_output",
           "test_job_cli_states.JobCliStateTests.test_missing_pid_retains_startup_running_state",
           "test_job_finalization.JobFinalizationTests.test_timeout_exit_waits_for_receipt_and_controller_exits_naturally",
           "test_job_expiry.JobExpiryTests.test_late_completion_can_succeed_or_fail_and_counts_as_terminal"]
    env["PYTHONPATH"] = str(ROOT/"tests")
    proc = subprocess.run(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True)
    print(proc.stdout, end="")
    if proc.returncode or not (re.search(r"Ran 16 tests in .*\s+OK\s*$", proc.stdout)):
        sys.exit(proc.returncode or 1)
elapsed = time.monotonic() - start
print(f"elapsed={elapsed:.2f}s")
if elapsed >= 30:
    sys.exit("FAIL: 30s deadline exceeded")
print("PASS omnilane tests=16 schedules=256 seeds=0..255")
