#!/usr/bin/env python3
"""Report whether the configured AA transport overlay still loads.

Prints `LEVEL<TAB>message[<TAB>row JSON]` lines for `omnilane doctor`. Always exits 0; the
caller decides how to grade the level. Nothing here contacts a provider.

Observes the same AA gate as dispatch: individual raw proof loss degrades only
its rows, while a broken shared anchor or contract still rejects the overlay.
"""
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "lib"))
from overlay_diagnostics import (known_engine_change_guidance, recovery_guidance,
                                 row_message, setup_groups, unproven_rows, validate_unproven)

UNPROVEN_ROWS = []
VENDOR_LINES = []


def emit(level: str, message: str) -> None:
    # Keep each diagnostic on one physical line, including untrusted metadata.
    def line(value):
        return str(value).replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")
    print(f"{level}\t{line(message)}")
    for row in UNPROVEN_ROWS:
        print(f"WARN\t{line(row_message(row))}\t{json.dumps(row, ensure_ascii=True)}")
    for row_level, message, details in VENDOR_LINES:
        print(f"{row_level}\t{line(message)}\t{json.dumps(details, ensure_ascii=True)}")
    raise SystemExit(0)


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def offenders(overlay_path: Path) -> list[str]:
    """Name the evidence entries that no longer match, for an actionable report."""
    import json

    try:
        overlay = json.loads(overlay_path.read_text())
    except (OSError, ValueError):
        return []
    found = []
    for entry in overlay.get("evidence", []):
        path = Path(entry.get("path", ""))
        tag = entry.get("vendor") or "untagged"
        if not path.exists():
            found.append(f"{tag}:missing {path}")
        elif digest(path) != entry.get("sha256"):
            found.append(f"{tag}:hash drift {path}")
    return found


def pending_summary(overlay: dict) -> str:
    from selector_recheck import pending_rows
    from probe_failure import public_reason
    held = {m["identity"]["vendor"]: m["pending_recheck"]["reason"]
            for m in overlay.get("mappings", []) if m.get("pending_recheck")}
    parts = [f"{vendor}: {reason}" for vendor, reason in sorted(held.items())]
    pending = pending_rows(overlay)
    if pending:
        parts.append(f"{len(pending)} selector(s) pending: " + "; ".join(
            f"{cid}: {public_reason(item['verdict_reason'])}" for cid, item in sorted(pending.items())))
    return "; ".join(parts)


def snapshot_summary(overlay: dict, registry: dict) -> str:
    from resign import VENDORS, unprobed
    invalidated = registry.get("_transport_invalidated_evidence", {})
    gaps = {vendor: unprobed(overlay, vendor, invalidated=invalidated) if invalidated
            else unprobed(overlay, vendor)
            for vendor in VENDORS}
    vendors = [vendor for vendor, rows in gaps.items() if rows]
    carried = registry.get("_transport_carry_forward", [])
    older = overlay.get("snapshot_id") != registry["snapshot"]["id"]
    if not (older or carried or vendors):
        return ""
    count = sum(len(rows) for rows in gaps.values())
    command = (f"omnilane resign --vendor {vendors[0]}" if len(vendors) == 1 else
               "omnilane resign" if vendors else "omnilane doctor")
    return (f"snapshot verification: {len(carried)} row(s) carried over; "
            f"{count} new and unprobed. Next: {command}")


def main() -> None:
    overlay_path = os.environ.get("OMNILANE_AA_TRANSPORT_OVERLAY", "")
    if "--pending" in sys.argv[2:]:
        try:
            pending = pending_summary(json.loads(Path(overlay_path).read_text()))
        except (OSError, ValueError, KeyError, TypeError):
            pending = ""
        if pending:
            print(f"pending re-check: {pending}")
        return
    if not overlay_path:
        if os.environ.get("OMNILANE_AA_OPERATOR_ASSERTED_HUMAN") == "1":
            emit("PASS", "no overlay configured; fine for a human operator, but a model caller "
                         "would be refused on every lane (README, 'Let your AI assistant drive omnilane')")
        emit("WARN", "no overlay configured, so a model caller is refused on every lane (runtime-mapping-unverified). First install: omnilane resign --init (human operator in a desktop terminal); manual fallback: docs/transport-overlay.md")
    if not Path(overlay_path).exists():
        emit("FAIL", f"configured overlay is missing: {overlay_path}")

    try:
        overlay = json.loads(Path(overlay_path).read_text())
        validate_unproven(overlay)
    except (OSError, ValueError) as error:
        emit("FAIL", f"invalid overlay diagnostics: {error}")

    try:
        import aa_policy
    except ImportError as error:
        emit("WARN", f"cannot import aa_policy: {error}")

    try:
        registry, _ = aa_policy.load_registry(str(REPO / "config" / "aa-model-policy.json"))
    except Exception as error:  # PolicyError, OSError, and anything else fails the gate
        detail = "; ".join(offenders(Path(overlay_path))) or str(error)
        engine_hint = (known_engine_change_guidance(REPO, Path(overlay_path))
                       if str(error) == "overlay transport contract digest mismatch" else None)
        emit("FAIL", f"overlay rejected, every dispatch is refused: {error} ({detail}); "
             + (engine_hint or recovery_guidance(REPO, Path(overlay_path))))

    tiers = registry.get("_transport_evidence_tiers", {})
    verified = Counter()
    for row in registry["scored_configs"]:
        if row["transport_mapping"].get("runtime_verified") is True:
            verified[row["vendor"], tiers.get(row["id"], "selector-only")] += 1
    summary = ", ".join(f"{vendor} {count} {tier}"
                        for (vendor, tier), count in sorted(verified.items())) or "none"

    try:
        rows, groups = setup_groups(unproven_rows(overlay, registry), {vendor for vendor, _ in verified})
        UNPROVEN_ROWS.extend(rows)
        VENDOR_LINES.extend(groups)
    except ValueError as error:
        emit("FAIL", f"invalid overlay diagnostics: {error}")
    pending = pending_summary(overlay)
    unproven = overlay.get("unproven", [])
    extra = f"; {len(unproven)} config(s) recorded unproven" if unproven else ""
    try:
        snapshot_hint = snapshot_summary(overlay, registry)
    except (ImportError, AttributeError):
        # Advisory counts must not hide the already-validated gate result when
        # maintenance helpers are unavailable (the drift check is also optional).
        snapshot_hint = "snapshot row counts unavailable"
    if snapshot_hint:
        extra += "; " + snapshot_hint
    weak = sorted({vendor for (vendor, tier) in verified if tier == "selector-only"})
    if weak:
        extra += (f"; {', '.join(weak)} prove only the request selector, re-probe to "
                  "record who answered")

    if pending:
        extra += f"; pending re-check: {pending}"
    carried = registry.get("_transport_carry_forward", [])
    if carried:
        extra += (f"; reused {len(carried)} unchanged row(s) from "
                  f"{carried[0]['source_snapshot_id']} to {carried[0]['target_snapshot_id']}")
    changed = registry.get("_transport_unverified", {})
    invalidated = registry.get("_transport_invalidated_evidence", {})
    if invalidated:
        configs = {row["id"]: row for row in registry["scored_configs"]}
        counts = Counter(configs[cid]["vendor"] for cid in invalidated)
        extra += f"; {len(invalidated)} row(s) invalidated by missing or changed probe evidence: "
        extra += "; ".join(f"{vendor} {count}; Next: omnilane resign --vendor {vendor}"
                           for vendor, count in sorted(counts.items()))
    contracts = set(changed) - set(invalidated)
    if contracts:
        extra += "; request contracts need verification: " + ", ".join(sorted(contracts))
    stale = registry.get("_stale_transport_vendors", [])
    # The gate hashes the path the overlay recorded. An update that installs beside
    # the old executable leaves that path intact, so only this comparison sees it.
    moved = []
    mismatched = []
    try:
        import resign
        report = resign.detect(overlay, resign.current_anchors())
        resign.origin_status(report)
        from verification_status import origin_guidance, team_wide_notices, first_time_vendor
        for vendor, entry in report.items():
            if not entry["cli"]:
                extra += f"; {vendor} not installed; skipped / 沒有安裝，略過"
                continue
            extra += (f"; {vendor} origin kind={entry['codesign'].get('kind')}, "
                      f"channels={json.dumps(entry['origin_channels'])}")
            for notice in team_wide_notices(vendor, entry["origin_channels"]):
                extra += "; " + notice
            if entry["cli_changed"] and not entry["origin_allowed"]:
                guidance = origin_guidance(vendor, entry["origin_reason"], entry["codesign"],
                                           first_time=first_time_vendor(entry))
                extra += "; " + guidance["message"] + " / " + guidance["message_zh_tw"]
        for vendor, entry in report.items():
            if (entry["cli"] and entry["recorded_cli_path"]
                    and entry["cli"] != entry["recorded_cli_path"]):
                mismatched.append(f"{vendor}: runs {entry['cli']}, "
                                  f"overlay pins {entry['recorded_cli_path']}")
            # Only what the overlay actually pinned can have moved.
            reasons = [reason for reason in entry["reasons"]
                       if reason.startswith("runs ") or reason.endswith(" changed")]
            if reasons and entry["recorded_cli_path"] and vendor not in stale:
                moved.append(f"{vendor}: {'; '.join(reasons)}")
    except Exception:  # noqa: BLE001 - a health line must never raise
        moved = []
        mismatched = []
    if mismatched:
        emit("FAIL", f"the runners no longer execute what the overlay pinned ({' | '.join(mismatched)}); "
                     f"run `omnilane resign`; still loading: {summary}{extra}")
    if moved and not stale:
        emit("WARN", f"the runners no longer execute what the overlay pinned ({' | '.join(moved)}); "
                     f"run `omnilane resign`; still loading: {summary}{extra}")
    if stale:
        detail = "; ".join(o for o in offenders(Path(overlay_path))) or "unknown cause"
        if moved:
            detail += "; also moved without going stale: " + " | ".join(moved)
        emit("WARN", f"stale vendor(s) {', '.join(stale)} degraded to unverified "
                     f"({detail}); run `omnilane resign`; still verified: {summary}{extra}")
    emit("WARN" if pending or changed else "PASS", f"verified mappings: {summary}{extra}")


main()
