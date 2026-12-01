#!/usr/bin/env python3
"""Carry verified rows across a tool change without sending a model request.

A vendor CLI update (new version, path or bytes), an edited runner, or a probe
engine whose new rules still accept every saved raw proof no longer re-probes
the whole vendor. Once the source gate has accepted the new executable (an
approved signer or install channel, or an operator --approve for a changed
signer), `omnilane resign` re-pins it in place and lists the vendor's rows as
"carried from the previous tool, pending dispatch confirmation". Dispatch then
confirms or refuses each row from the model the CLI reports for real work
(dispatch_confirmation.py).

What still costs requests is unchanged: rows with no evidence, expired or
damaged evidence, a changed request contract, environment-failed rows, and
`--full`, which re-probes a whole vendor on demand.
"""
from __future__ import annotations

import copy
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_overlay  # noqa: E402
import cli_provenance  # noqa: E402
import transport_compat  # noqa: E402

KEY = "dispatch_confirmation"
# Holds a carry resolves: the source gate passed, the CLI is present, --version ran.
# Probe regressions and unfinished sweeps keep their marks.
RESOLVED_HOLDS = ("signer gate refused", "CLI not found", "canary failed")


def reason(vendor: str, entry: dict, same_snapshot: bool) -> str | None:
    """Why this vendor's rows can be carried, or None when they cannot."""
    if not entry.get("cli") or not entry.get("drifted"):
        return None
    runner_name = build_overlay.RUNNERS[vendor]
    reasons = entry.get("reasons", [])
    if any("pins no executable" in r or r == f"{runner_name} is not pinned" for r in reasons):
        return None  # Nothing verified to carry from.
    parts = []
    if entry.get("cli_changed"):
        parts.append("cli-changed")
    if f"{runner_name} changed" in reasons:
        parts.append("runner-changed")
    if entry.get("engine_reprobe_ids") and same_snapshot:
        parts.append("engine-changed")
    return "+".join(parts) or None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def repin(overlay: dict, vendor: str, entry: dict, anchors: dict, why: str, version: str | None) -> dict:
    """A copy of overlay whose vendor pins name today's executables; mappings unchanged
    except an engine-contract digest the current engine has already re-judged."""
    new = copy.deepcopy(overlay)
    cli, runner = Path(entry["cli"]), Path(anchors["runner"])
    runner_name = build_overlay.RUNNERS[vendor]
    old_cli_sha = None
    for item in new["evidence"]:
        if item.get("vendor") != vendor:
            continue
        if Path(item["path"]).name == runner_name:
            item.update(path=str(runner), sha256=build_overlay.sha256(runner))
            continue
        old_cli_sha = item.get("sha256")
        item.update(path=str(cli), sha256=build_overlay.sha256(cli),
                    codesign=entry.get("codesign") or cli_provenance.facts(cli))
        if version:
            item["cli_version"] = version
        else:
            item.pop("cli_version", None)
    engine_ids = set(entry.get("engine_reprobe_ids", [])) if "engine-changed" in why else set()
    for mapping in new["mappings"]:
        hold = mapping.get("pending_recheck")
        if mapping["identity"]["vendor"] == vendor and isinstance(hold, dict) \
                and hold.get("reason") in RESOLVED_HOLDS:
            mapping.pop("pending_recheck")
        if mapping.get("config_id") in engine_ids:
            row = build_overlay.ROWS[mapping["config_id"]]
            mapping["transport_contract_digest"] = transport_compat.digest(dict(
                version=transport_compat.VERSION, engine=transport_compat.engine_contract(),
                selector=transport_compat.selector_contract(row)))
    ids = sorted(m["config_id"] for m in new["mappings"]
                 if m["identity"]["vendor"] == vendor and m["config_id"] in build_overlay.ROWS)
    new_sha = next(e["sha256"] for e in new["evidence"] if e.get("vendor") == vendor
                   and Path(e["path"]).name != runner_name)
    pending = new.get(KEY) if isinstance(new.get(KEY), dict) else {}
    pending[vendor] = dict(since=_now(), reason=why, cli_sha256=new_sha,
                           previous_cli_sha256=old_cli_sha, config_ids=ids)
    new[KEY] = pending
    return new


def retain(staged: dict, overlay: dict, passed: dict[str, list[str]]) -> None:
    """Keep pending records across a rebuild; freshly probed rows leave the list."""
    previous = overlay.get(KEY)
    if not isinstance(previous, dict):
        return
    kept = {}
    for vendor, item in previous.items():
        if not isinstance(item, dict):
            continue
        pin = next((e.get("sha256") for e in staged.get("evidence", []) if e.get("vendor") == vendor
                    and Path(str(e.get("path"))).name != build_overlay.RUNNERS.get(vendor)), None)
        if pin != item.get("cli_sha256"):
            continue  # The rebuild pinned another executable; nothing carried applies to it.
        mapped = {m["config_id"] for m in staged.get("mappings", [])}
        ids = sorted(set(item.get("config_ids", [])) & mapped - set(passed.get(vendor, [])))
        if ids:
            kept[vendor] = dict(item, config_ids=ids)
    if kept:
        staged[KEY] = kept


def plan_summary(entry: dict, ids: list[str], why: str) -> dict:
    return dict(carried_from_tool=dict(reason=why, config_ids=ids, real_requests=0))


def dump(overlay: dict) -> bytes:
    return (json.dumps(overlay, indent=2, ensure_ascii=False) + "\n").encode()
