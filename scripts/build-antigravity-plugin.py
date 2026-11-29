#!/usr/bin/env python3
"""Build an isolated Antigravity plugin from this Git checkout."""

import argparse
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "scripts/antigravity-release-files.txt"
OVERVIEW = "docs/antigravity-plugin.md"
REQUIRED = {
    OVERVIEW, "plugin.json", "VERSION", "LICENSE", "routing.yaml",
    "bin/omnilane", "config/aa-model-policy.json",
    "config/transport-compatibility.json", "scripts/dispatch.sh",
    "skills/omnilane/SKILL.md",
}
REGULAR_MODES = {"100644", "100755"}


def reviewed_paths(data):
    paths = []
    for line in data.decode("utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        path = PurePosixPath(line)
        if (not path.parts or path.is_absolute() or path.as_posix() != line
                or ".." in path.parts or ".git" in path.parts or line == "README.md"):
            raise ValueError(f"invalid path in {MANIFEST}: {line}")
        paths.append(line)
    if len(set(paths)) != len(paths):
        raise ValueError(f"duplicate path in {MANIFEST}")
    missing = REQUIRED.difference(paths)
    if missing:
        raise ValueError("missing release paths: " + ", ".join(sorted(missing)))
    return paths


def build(root, output):
    """Package approved ordinary blobs from one commit, with a clean tracked tree."""
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root)

    commit = git("rev-parse", "--verify", "HEAD^{commit}").decode("ascii").strip()
    if git("-c", "core.fileMode=true", "status", "--porcelain=v1", "--untracked-files=no",
           "--ignore-submodules=none"):
        raise ValueError("tracked files have staged or unstaged changes; use a clean checkout")
    flags = git("ls-files", "-v", "-z").split(b"\0")
    if any(row[:1] == b"S" or row[:1].islower() for row in flags):
        raise ValueError("tracked files use skip-worktree or assume-unchanged; use a full checkout")

    tree = {}
    for entry in git("ls-tree", "-r", "-z", commit).decode("utf-8", "surrogateescape").split("\0"):
        if entry:
            metadata, relative = entry.split("\t", 1)
            tree[relative] = metadata.split()

    def ordinary_blob(relative):
        mode, kind, oid = tree.get(relative, ("", "", ""))
        if kind != "blob" or mode not in REGULAR_MODES:
            raise ValueError(f"not an ordinary committed file: {relative}")
        return oid, int(mode[-3:], 8)

    manifest_oid, _ = ordinary_blob(MANIFEST)
    paths = reviewed_paths(git("cat-file", "blob", manifest_oid))
    payload = {relative: ordinary_blob(relative) for relative in paths}
    output.mkdir()
    for relative, (oid, mode) in sorted(payload.items()):
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("xb") as stream:
            stream.write(git("cat-file", "blob", oid))
        destination.chmod(mode)

    # Antigravity presents README.md as the plugin overview. Keep the
    # repository README (which describes the multi-tool layout) out of it.
    shutil.copyfile(output / OVERVIEW, output / "README.md")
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
