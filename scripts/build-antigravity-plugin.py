#!/usr/bin/env python3
"""Build an isolated Antigravity plugin from this Git checkout."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "plugin.json", "VERSION", "LICENSE", "routing.yaml",
    "routing.local.yaml.example", "local.sh.example",
    "docs/aa-model-coverage-2026-09-05.json",
    "docs/antigravity-plugin.md", "docs/codex-transport-recovery.md",
    "docs/completion-wakeup.md", "docs/grok-unconfined-work.md",
    "docs/native-executor.md", "docs/task-transport.md",
    "docs/transport-overlay.md",
    "docs/reports/aa-rebaseline-2026-11-19-v2.md",
    "docs/reports/aa-rebaseline-2026-11-18.md",
    "docs/reports/aa-rebaseline-2026-11-17.md",
}
TREES = ("bin/", "benchmarks/", "completions/", "config/", "scripts/", "skills/", "ui/")
SKIP = {"scripts/build-antigravity-plugin.py", "scripts/check.sh"}
REQUIRED = {
    "bin/omnilane", "config/aa-model-policy.json",
    "config/transport-compatibility.json", "scripts/dispatch.sh",
    "skills/omnilane/SKILL.md",
}


def build(root, output):
    """Copy only tracked payload files; never copy local overrides or caches."""
    listing = subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=root)
    payload = {}
    for entry in listing.decode("utf-8").split("\0"):
        if not entry:
            continue
        metadata, relative = entry.split("\t", 1)
        if relative in SKIP or (relative not in FILES and not relative.startswith(TREES)):
            continue
        mode, _, stage = metadata.split()
        source = root / relative
        if (stage != "0" or mode not in {"100644", "100755"} or
                source.resolve() != source or not source.is_file()):
            raise ValueError(f"not an ordinary tracked file: {relative}")
        payload[relative] = int(mode[-3:], 8)

    missing = (FILES | REQUIRED) - payload.keys()
    if missing:
        raise ValueError("missing tracked files: " + ", ".join(sorted(missing)))

    output.mkdir()
    for relative, mode in sorted(payload.items()):
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / relative, destination)
        destination.chmod(mode)

    # Antigravity presents README.md as the plugin overview. Keep the
    # repository README (which describes the multi-tool layout) out of it.
    shutil.copyfile(root / "docs/antigravity-plugin.md", output / "README.md")
    (output / "README.md").chmod(0o644)
    return len(payload) + 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new output directory (must not exist)")
    args = parser.parse_args()
    try:
        count = build(ROOT, args.output)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Antigravity plugin build failed: {exc}\n")
    print(f"Built {count} files in {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
