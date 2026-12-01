"""Private, short-lived references to successful probes from an unfinished re-sign.

The dispatch loader never reads this file. Every restored row is re-judged from
its original, hash-pinned streams, then goes through normal overlay validation.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import stat
from datetime import datetime, timezone
from pathlib import Path

import aa_policy
import build_overlay
import origin_policy
import probe_failure
import probe_sweep
import transport_compat


def binding(vendor, live, live_digest, anchors, signer, version, recorded, recorded_path):
    if signer.get("kind") in (None, "invalid", "unsigned", "unverifiable") or not version:
        return None
    try:
        channels = [{k: v for k, v in channel.items() if k != "approved_at"}
                    for channel in origin_policy.channels_for(vendor, recorded, recorded_path)]
        files = {key: [str(path), build_overlay.sha256(path)] for key, path in anchors.items()}
        engine = transport_compat.engine_contract()
        for module in (probe_failure, transport_compat, build_overlay):
            path = Path(module.__file__)
            engine[path.name] = build_overlay.sha256(path)
        contracts = [(entry, transport_compat.row_contract(build_overlay.ROWS[entry["config_id"]]))
                     for entry in probe_sweep.plan(vendor)]
        return transport_compat.digest(dict(host=socket.gethostname(), vendor=vendor,
            live=str(live.resolve()), base=live_digest, snapshot=build_overlay.REGISTRY["snapshot"]["id"],
            cli_version=version, executables=files, signer=signer, channels=channels,
            engine=engine, contracts=contracts, archive=transport_compat.archive()[1]))
    except (OSError, ValueError, KeyError, TypeError):
        return None


def within_lifetime(stamp, now):
    try:
        age = now - datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        return 0 <= age.total_seconds() < probe_failure.COOLDOWN.total_seconds()
    except (AttributeError, TypeError, ValueError, OverflowError):
        return False


def proof_files(directory, entry):
    name = entry["name"]
    return {suffix: {"path": str(path), "sha256": aa_policy.evidence_digest(str(path))}
            for suffix in probe_failure.RAW_SUFFIXES
            if (path := directory / (name + "." + suffix)).exists()}


def proven_pass(root, entry, vendor, identity, now, minimum):
    descriptor, verdict = probe_failure.judge(root, entry, vendor,
        probe_sweep.command(vendor, entry["model"], entry["effort"]), probe_sweep.TOKENS[vendor])
    observed = descriptor.get("resign_cli", {})
    return (verdict[0] == "pass" and descriptor.get("evidence_tier") == verdict[3]
            and descriptor.get("observed_model") == verdict[2] and observed.get("binding") == identity
            and observed.get("config_id") == entry["config_id"]
            and within_lifetime(descriptor.get("probed_at"), now)
            and not transport_compat.expired(descriptor.get("expires_at"))
            and probe_failure.TIER_RANK[verdict[3]] >= probe_failure.TIER_RANK[minimum])


def place(files, directory, name):
    """Replace a staged proof as a unit, including absence of optional sidecars."""
    if not {"json", "stdout", "stderr"} <= set(files) <= set(probe_failure.RAW_SUFFIXES):
        raise ValueError("incomplete selector evidence")
    for suffix in probe_failure.RAW_SUFFIXES:
        target = directory / (name + "." + suffix)
        if suffix not in files:
            target.unlink(missing_ok=True)
            continue
        shutil.copyfile(files[suffix]["path"], target)
        if aa_policy.evidence_digest(str(target)) != files[suffix]["sha256"]:
            raise ValueError("selector evidence changed during staging")


class Checkpoint:
    def __init__(self, home, vendor, identity):
        self.path = home / ("resign-checkpoint-" + vendor + ".json")
        self.runs = home / "transport-evidence"
        self.vendor = vendor
        self.identity = identity

    def _read(self):
        fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > 256 * 1024):
                return {}
            data = json.loads(stream.read(256 * 1024 + 1))
        if (isinstance(data, dict) and data.get("version") == 1 and
                data.get("binding") == self.identity and isinstance(data.get("rows"), dict)):
            return data["rows"]
        return {}

    def files(self, row, entry):
        sweep = row["sweep"]
        if not isinstance(sweep, str) or not re.fullmatch(r"resign-[0-9]{8}-[0-9]{6}(?:-[0-9a-f]{4})?", sweep):
            raise ValueError("invalid checkpoint run")
        root = self.runs / sweep
        directory = root / "evidence"
        if root.is_symlink() or directory.is_symlink() or self.runs.is_symlink():
            raise ValueError("invalid checkpoint directory")
        files = proof_files(directory, entry)
        if {key: item["sha256"] for key, item in files.items()} != row["digests"]:
            raise ValueError("checkpoint evidence changed")
        return files

    def validated(self, eligible, minimum, *, now=None):
        if not self.identity:
            return {}
        try:
            records = self._read()
        except (OSError, ValueError, RecursionError):
            return {}
        now = now or datetime.now(timezone.utc)
        accepted = {}
        for entry in probe_sweep.plan(self.vendor):
            cid = entry["config_id"]
            if cid not in eligible or cid not in records:
                continue
            try:
                row = records[cid]
                if not within_lifetime(row["saved_at"], now):
                    continue
                self.files(row, entry)
                if proven_pass(self.runs / row["sweep"], entry, self.vendor, self.identity,
                               now, minimum.get(cid, "selector-only")):
                    accepted[cid] = row
            except (OSError, KeyError, AttributeError, TypeError, ValueError, RecursionError):
                continue
        return accepted

    def save(self, root, fresh, prior):
        if not self.identity:
            return
        rows = dict(prior)
        now = datetime.now(timezone.utc)
        for entry in probe_sweep.plan(self.vendor):
            cid = entry["config_id"]
            if cid not in fresh:
                continue
            try:
                if not proven_pass(root, entry, self.vendor, self.identity, now, "selector-only"):
                    continue
                files = proof_files(root / "evidence", entry)
                rows[cid] = dict(sweep=root.name, saved_at=now.isoformat(),
                                 digests={key: item["sha256"] for key, item in files.items()})
            except (OSError, KeyError, AttributeError, TypeError, ValueError, RecursionError):
                continue
        if rows:
            aa_policy.atomic_json(self.path, dict(version=1, binding=self.identity, rows=rows))
