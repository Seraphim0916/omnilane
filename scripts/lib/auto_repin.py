#!/usr/bin/env python3
"""Silent zero-request in-place re-pinning on dispatch for approved tool updates.

When a vendor's CLI or runner changed while its signer and install location remain
within the host's approved origin channels and existing raw probe evidence is
intact, dispatch may re-pin the overlay in place under the host's resign lock
without issuing any model request. Any failure (unapproved signer/origin,
tampered evidence, busy lock, disabled via OMNILANE_AUTO_REPIN=0, or SHA-pinned
overlay) fails closed and leaves the live overlay untouched.
"""
from __future__ import annotations

import argparse
import copy
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aa_policy  # noqa: E402
import build_overlay  # noqa: E402
import resign  # noqa: E402
import resign_plan  # noqa: E402
import tool_carry  # noqa: E402


def _read_live_nofollow(live: Path) -> bytes:
    """Read `live` safely with O_NOFOLLOW and verify it is a regular file."""
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(str(live), flags)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise OSError("overlay is not a regular file")
        chunks = []
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(fd)


def _parent_dir_safe(parent: Path) -> bool:
    """Return True iff `parent` is a real directory and not group/world-writable."""
    if parent.is_symlink():
        return False
    try:
        st = os.lstat(parent)
    except OSError:
        return False
    return stat.S_ISDIR(st.st_mode) and (st.st_mode & 0o022) == 0


def auto_repin_vendor(vendor: str, live: Path, *, log=None) -> bool:
    """Attempt zero-request in-place re-pin for `vendor` on `live` overlay.

    Returns True iff `live` was safely re-pinned and verified; False otherwise.
    """
    if log is None:
        log = lambda msg: print(msg, file=sys.stderr)
    if os.environ.get("OMNILANE_AUTO_REPIN", "1") == "0":
        return False
    if os.environ.get("OMNILANE_AA_OVERLAY_SHA256"):
        return False
    if not vendor or not live or live.is_symlink() or not live.is_file():
        return False
    if not _parent_dir_safe(live.parent):
        return False

    with resign.resign_lock(live) as holder:
        if holder is not None:
            return False
        if not _parent_dir_safe(live.parent):
            return False
        try:
            original = _read_live_nofollow(live)
            overlay = json.loads(original)
            overlay_sha = hashlib.sha256(original).hexdigest()
            anchors = resign.current_anchors()
            transition = overlay.get("snapshot_id") != build_overlay.REGISTRY["snapshot"]["id"]
            report = (resign.detect(overlay, anchors, carry_proofs={})
                      if transition else resign.detect(overlay, anchors))
            candidate = copy.deepcopy(build_overlay.REGISTRY)
            aa_policy.validate_transport_overlay(candidate, overlay, overlay_sha)
        except (aa_policy.PolicyError, OSError, ValueError, KeyError, TypeError):
            return False

        # M3 security redline: fail closed if ANY row has invalidated raw probe evidence.
        if (candidate.get("_transport_invalidated_evidence")
                or candidate.get("_transport_invalidated_evidence_all")):
            return False

        entry = report.get(vendor)
        if not entry or entry.get("invalidated"):
            return False
        if any(r.get("invalidated") for r in report.values() if isinstance(r, dict)):
            return False

        resign.inspect_pinned_cli(overlay, entry, bool(entry.get("drifted")) and transition)
        why = tool_carry.reason(vendor, entry, not transition)
        if not why:
            return False
        allowed, _ = resign.gate(entry, False)
        if not allowed:
            return False
        alive, detail = resign.canary(entry["cli"])
        if not alive:
            return False

        version = (detail if entry["cli_changed"]
                   else resign_plan.source_pin(overlay, vendor, entry["cli"]).get("cli_version"))
        new = tool_carry.repin(overlay, vendor, entry, anchors[vendor], why, version)
        ids = new[tool_carry.KEY][vendor]["config_ids"]
        data = tool_carry.dump(new)

        # H4: Stage and verify on a private temp file BEFORE creating backup or touching `live`.
        staged_fd, staged_name = tempfile.mkstemp(prefix=f".{live.name}.repin.", dir=str(live.parent))
        staged_path = Path(staged_name)
        replaced = False
        prev_overlay_env = os.environ.get("OMNILANE_AA_TRANSPORT_OVERLAY")
        try:
            with os.fdopen(staged_fd, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            os.chmod(staged_path, 0o600)
            resign.verified(staged_path)
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            backup = live.with_name(f"{live.name}.before-carry-{stamp}-{os.getpid()}")
            shutil.copy2(live, backup)
            os.replace(staged_path, live)
            replaced = True
        except (aa_policy.PolicyError, OSError, ValueError, KeyError, TypeError):
            return False
        finally:
            if prev_overlay_env is None:
                os.environ.pop("OMNILANE_AA_TRANSPORT_OVERLAY", None)
            else:
                os.environ["OMNILANE_AA_TRANSPORT_OVERLAY"] = prev_overlay_env
            if not replaced and staged_path.exists():
                try:
                    staged_path.unlink()
                except OSError:
                    pass

        log(
            f"omnilane: {vendor}: {why} under an approved source; "
            f"auto re-pinned {len(ids)} verified row(s) in place (0 real requests), "
            f"pending dispatch confirmation / 已於核准來源下自動就地重釘 {len(ids)} 列（0 次模型請求），待派工確認"
        )
        return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Silent zero-request auto re-pin for one vendor.")
    parser.add_argument("--vendor", required=True)
    parser.add_argument("--overlay", required=True)
    args = parser.parse_args(argv)
    ok = auto_repin_vendor(args.vendor, Path(args.overlay).expanduser())
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
