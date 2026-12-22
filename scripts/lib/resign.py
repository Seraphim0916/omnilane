#!/usr/bin/env python3
"""Re-sign this host's AA transport overlay after a vendor CLI changed.

Vendor CLIs update themselves, so the overlay's executable pins go stale as
routine traffic, and every lane of that vendor is then refused. This finds the
drift and, when it is safe to, repairs it without an operator:

    detect drift -> check the signer -> canary -> re-probe into a staging root
    -> build and load the staged overlay -> one smoke dispatch per re-probed vendor
    -> atomically publish the verified candidate

A changed executable is re-probed only through a matching host-local source
channel: a verified Developer ID or an explicitly trusted installation kind and
location. Channels do not grant dispatch authority; fresh probe evidence is still
required. Retained selectors use bounded unattended retries; other missing and
environment-failed rows keep the existing retry rules: unattended environment
retries wait 20 hours, while interactive runs or
--retry-failed bypass only cooldown. --approve is one-shot and cannot waive
invalid, unsigned macOS or unverifiable signatures. --trust-origin requires a
terminal and explicit confirmation; --trust-adhoc retains local location trust.
Exit codes: 0 nothing to do, or re-signed and verified; 10 drift found (--check);
20 drift needs an operator; 30 attempted and rolled back; 40 host configuration
failed (EXIT_HOST_CONFIG); 50 another resign is running on this host (EXIT_BUSY);
60 partially re-signed, retained selectors pending re-check (also --check);
2 no overlay configured (also argparse usage errors).
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import fcntl
import filecmp
import hashlib
import json
import os
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aa_policy  # noqa: E402
import build_overlay  # noqa: E402
import cli_provenance  # noqa: E402
import origin_policy  # noqa: E402
import probe_sweep  # noqa: E402
import probe_failure  # noqa: E402
import selector_recheck  # noqa: E402
import resign_plan  # noqa: E402
import resign_checkpoint  # noqa: E402
import transport_compat  # noqa: E402
import tool_carry  # noqa: E402
import dispatch_confirmation  # noqa: E402
from overlay_diagnostics import recovery_guidance  # noqa: E402
from evidence_integrity import INVALIDATED_REASON, FAILED_INVALIDATED_REASON  # noqa: E402

EXIT_OK, EXIT_DRIFT, EXIT_OPERATOR, EXIT_ROLLED_BACK, EXIT_UNCONFIGURED = 0, 10, 20, 30, 2
EXIT_HOST_CONFIG = 40
EXIT_BUSY = 50
EXIT_PARTIAL = 60
VENDORS = probe_sweep.VENDORS


def sha256(path: Path) -> str:
    return build_overlay.sha256(path)


def current_anchors() -> dict[str, dict[str, Path]]:
    """What the runners would execute right now, per vendor."""
    anchors = {}
    for vendor in VENDORS:
        found = shutil.which(build_overlay.cli_command(build_overlay.CLI_NAMES[vendor]))
        anchors[vendor] = {
            "cli": Path(found).resolve() if found else None,
            "runner": build_overlay.REPO / "scripts/runners" / build_overlay.RUNNERS[vendor],
        }
    return anchors


def detect(overlay: dict, anchors: dict[str, dict[str, Path]], *, carry_proofs=None) -> dict[str, dict]:
    """Per vendor: what no longer matches the live overlay, and the signer it recorded."""
    report = {}
    registry_snapshot = build_overlay.REGISTRY["snapshot"]["id"]
    cross_snapshot = overlay.get("snapshot_id") != registry_snapshot
    compatible, expired_ids, invalidated_ids, verified_counts = set(), set(), set(), {}
    validated_invalidated_ids = set()
    engine_changed_ids = set()
    contract_changes = set()
    annotations = {}
    source_engine_matches = False
    candidate = copy.deepcopy(build_overlay.REGISTRY)
    try:
        aa_policy.validate_transport_overlay(candidate, overlay, "maintenance-inspection",
                                             allow_known_engine_change=True)
        compatible = {item["config_id"] for item in candidate["_transport_carry_forward"]}
        if carry_proofs is not None:
            carry_proofs.update({item["config_id"]: item["evidence_refs"]
                                 for item in candidate["_transport_carry_forward"]})
        if cross_snapshot:
            source_rows, source, _ = transport_compat.source_rows(overlay, build_overlay.REGISTRY)
            source_engine_matches = bool(source and source["engine"] == transport_compat.engine_contract())
            contract_changes = {cid for cid, reason in candidate["_transport_unverified"].items()
                                if reason == "request-contract-changed"}
            if source_engine_matches:
                annotations = resign_plan.annotation_proofs(overlay, source_rows, source, contract_changes,
                                                           candidate["_stale_transport_vendors"])
                if carry_proofs is not None:
                    carry_proofs.update(annotations)
        expired_ids = {cid for cid, reason in candidate["_transport_unverified"].items()
                       if reason == "evidence-expired"}
        invalidated_ids = set(candidate.get("_transport_invalidated_evidence", {}))
        validated_invalidated_ids = set(candidate.get("_transport_invalidated_evidence_all", {}))
        engine_changed_ids = set(candidate.get("_transport_engine_changed", {}))
        verified_counts = {vendor: sum(row["vendor"] == vendor and
                                       row["transport_mapping"].get("runtime_verified") is True
                                       for row in candidate["scored_configs"]) for vendor in VENDORS}
    except aa_policy.EvidenceDirectoryError:
        raise  # A foreign sweep must not be reported as current or re-sealed.
    except (aa_policy.PolicyError, OSError, KeyError, TypeError):
        pass  # Unknown or damaged sources cannot save any probe work.
    for vendor in VENDORS:
        recorded = [entry for entry in overlay.get("evidence", []) if entry.get("vendor") == vendor]
        runner_name = build_overlay.RUNNERS[vendor]
        recorded_cli = next((e for e in recorded if Path(e["path"]).name != runner_name), None)
        recorded_runner = next((e for e in recorded if Path(e["path"]).name == runner_name), None)
        reasons = []
        cli, runner = anchors[vendor]["cli"], anchors[vendor]["runner"]
        if cli is None:
            reasons.append(f"{build_overlay.cli_command(build_overlay.CLI_NAMES[vendor])} is not on PATH")
        elif recorded_cli is None:
            reasons.append("the overlay pins no executable for this vendor")
        elif str(cli) != recorded_cli["path"]:
            # doctor hashes the recorded path, which an update leaves behind untouched.
            reasons.append(f"runs {cli}, overlay pins {recorded_cli['path']}")
        elif sha256(cli) != recorded_cli["sha256"]:
            reasons.append(f"{cli} changed")
        if recorded_runner is None or not runner.is_file():
            reasons.append(f"{runner_name} is not pinned")
        elif str(runner) != recorded_runner["path"] or sha256(runner) != recorded_runner["sha256"]:
            reasons.append(f"{runner_name} changed")
        cli_changed = any(runner_name not in reason for reason in reasons)
        executables_unchanged = not reasons
        changed = [m["config_id"] for m in overlay.get("mappings", [])
                   if m["identity"]["vendor"] == vendor and m["config_id"] in build_overlay.ROWS
                   and m["config_id"] not in compatible | expired_ids | invalidated_ids] if cross_snapshot else []
        engine_reprobe = sorted(cid for cid in engine_changed_ids
                                if build_overlay.ROWS.get(cid, {}).get("vendor") == vendor)
        snapshot_only = (bool(changed) and executables_unchanged and source_engine_matches
                         and str(runner) == recorded_runner["path"] and not engine_reprobe
                         and set(changed) <= contract_changes)
        notes = set(changed).intersection(annotations)
        if notes:
            reasons.append(f"{len(notes)} verified selector(s) have revised score explanations")
        if set(changed) - notes:
            reasons.append(f"{len(set(changed) - notes)} request contract(s) need verification after the score registry "
                           f"moved from {overlay.get('snapshot_id')} to {registry_snapshot}")
        reprobe_ids = invalidated_ids | engine_changed_ids
        missing = (unprobed(overlay, vendor, invalidated=reprobe_ids) if reprobe_ids
                   else unprobed(overlay, vendor))
        missing = sorted(set(missing) | set(engine_reprobe))
        invalidated = sorted(cid for cid in invalidated_ids if build_overlay.ROWS[cid]["vendor"] == vendor)
        failed = probe_failure.failed_probes(overlay, vendor, invalidated=validated_invalidated_ids)
        pending_selectors = selector_recheck.pending_rows(overlay, vendor)
        stale = bool(reasons or changed)
        expired = sorted(cid for cid in expired_ids if build_overlay.ROWS[cid]["vendor"] == vendor)
        if expired:
            reasons.append(f"{len(expired)} configuration(s) have expired probe evidence: "
                           + ", ".join(expired))
        if failed:
            causes = ", ".join(sorted({item["reason"] for item in failed.values()}))
            reasons.append(f"{len(failed)} configuration(s) failed their last probe for an environment "
                           f"reason ({causes}): " + ", ".join(sorted(failed)))
        if pending_selectors:
            reasons.append(f"{len(pending_selectors)} selector(s) pending re-check: "
                           + ", ".join(sorted(pending_selectors)))
        if missing:
            reasons.append(f"{len(missing)} configuration(s) never probed on this host: "
                           + ", ".join(missing))
        if invalidated:
            reasons.append(f"{len(invalidated)} row(s) invalidated by missing or changed probe evidence; "
                           f"run omnilane resign --vendor {vendor}")
        if engine_reprobe:
            reasons.append(f"{len(engine_reprobe)} saved probe proof(s) use a recognized older engine contract "
                           "and must be re-probed")
        if any(m.get("pending_recheck") and m["identity"]["vendor"] == vendor
               for m in overlay.get("mappings", [])):
            reasons.append("pending re-check")
        report[vendor] = {
            "vendor": vendor,
            "drifted": bool(reasons),
            "reasons": reasons,
            "snapshot_only": snapshot_only,
            # Unchanged executables mean what they already answered still stands,
            # so only the rows with no evidence need a probe.
            "only_missing": (executables_unchanged and bool(missing or failed or expired)
                             and not changed and not engine_reprobe),
            "unprobed": missing,
            "expired": expired,
            "failed_environment": failed,
            "cli": str(cli) if cli else None,
            "cli_changed": cli_changed,
            "recorded_cli_path": recorded_cli["path"] if recorded_cli else None,
            "recorded_codesign": recorded_signer(recorded_cli),
        }
        if source_engine_matches and (set(changed) & contract_changes or report[vendor]["only_missing"]):
            report[vendor]["snapshot_only"] = snapshot_only or report[vendor]["only_missing"]
            report[vendor]["changed_request_contracts"] = sorted((set(changed) & contract_changes) - notes)
            if notes:
                report[vendor]["metadata_only_config_ids"] = sorted(notes)
        if invalidated:
            report[vendor]["invalidated_evidence"] = invalidated
        if engine_reprobe:
            report[vendor]["engine_reprobe_count"] = len(engine_reprobe)
            report[vendor]["engine_reprobe_ids"] = engine_reprobe
        deterministic = selector_recheck.deterministic_rows(overlay, vendor)
        if deterministic:
            report[vendor]["deterministic_failures"] = deterministic
        if pending_selectors:
            report[vendor].update(stale=stale, pending_count=len(pending_selectors),
                                  verified_count=verified_counts.get(vendor, 0),
                                  mapping_pending="pending re-check" in reasons,
                                  pending_selectors={cid: probe_failure.public_reason(item["verdict_reason"])
                                                     for cid, item in pending_selectors.items()})
    return report


NOT_PROBED = "not probed on this host"


def unprobed(overlay: dict, vendor: str, *, invalidated=()) -> list[str]:
    """Configurations this vendor could run here that no probe ever answered.

    A row the probe plan gained after the last sweep either appears in unproven[]
    as not probed, or, from an overlay built before the plan listed it, nowhere.
    Failed probes are classified separately by probe_failure.failed_probes;
    conclusive failures remain findings rather than gaps. A vendor with no
    verified mapping was never set up on this host, which is not drift either.
    """
    changed_ids = {u["config_id"] for u in overlay.get("unproven", [])
                   if u.get("verdict_reason") in ("request contract changed", INVALIDATED_REASON)}
    if not any(build_overlay.ROWS[m["config_id"]]["vendor"] == vendor
               for m in overlay.get("mappings", []) if m.get("config_id") in build_overlay.ROWS) \
            and not any(build_overlay.ROWS.get(cid, {}).get("vendor") == vendor for cid in changed_ids):
        return []
    mapped = {m.get("config_id") for m in overlay.get("mappings", [])} - set(invalidated)
    reasons = {u.get("config_id"): u.get("verdict_reason") for u in overlay.get("unproven", [])}
    return sorted(cid for cid in build_overlay.PROVEN
                  if cid in build_overlay.ROWS
                  and build_overlay.ROWS[cid]["vendor"] == vendor and cid not in mapped
                  and reasons.get(cid, NOT_PROBED) in (NOT_PROBED, "request contract changed", INVALIDATED_REASON))


def recorded_signer(entry: dict | None) -> dict | None:
    """The signer the overlay recorded for a CLI, with any waiver the operator attached."""
    if not entry:
        return None
    signer = dict(entry.get("codesign") or {})
    if entry.get("operator_trust"):
        signer["operator_trust"] = entry["operator_trust"]
    return signer or None


def gate(vendor_report: dict, approved: bool) -> tuple[bool, str]:
    if not vendor_report["cli"]:
        return False, "the CLI is not installed"
    if vendor_report.get("only_missing"):
        return True, "the executable is unchanged; probing only missing or environment-failed configurations"
    if not vendor_report["cli_changed"]:
        return True, "CLI unchanged; re-verify the changed request or runner contracts"
    current = vendor_report.get("codesign") or cli_provenance.facts(vendor_report["cli"])
    vendor_report["codesign"] = current
    allowed, reason = origin_policy.gate(
        vendor_report.get("vendor"), vendor_report["recorded_codesign"],
        vendor_report["recorded_cli_path"], current, vendor_report["cli"])
    vendor_report["origin_reason"] = reason
    if not allowed and approved and reason not in ("invalid", "unsigned", "unverifiable", "policy-invalid"):
        return True, f"approved by operator ({reason})"
    if not allowed:
        from verification_status import origin_guidance, first_time_vendor
        guidance = origin_guidance(vendor_report.get("vendor"), reason, current,
                                   first_time=first_time_vendor(vendor_report))
        return False, guidance["message"] + " / " + guidance["message_zh_tw"]
    return True, reason
def canary(cli: str, runner=subprocess.run) -> tuple[bool, str]:
    try:
        result = runner([cli, "--version"], capture_output=True, text=True, timeout=30,
                        stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as error:
        return False, f"--version did not run: {error.__class__.__name__}"
    text = (result.stdout or result.stderr).strip().splitlines()
    if result.returncode != 0 or not text:
        return False, f"--version exited {result.returncode}"
    return True, text[0][:80]


def previous_root(overlay: dict) -> Path | None:
    for entry in overlay.get("evidence", []):
        if "vendor" not in entry and Path(entry["path"]).name == "probe-manifest.json":
            return Path(entry["path"]).parent
    return None


def keep_failed_output(source: Path, target: Path, name: str) -> list[Path]:
    """Set aside this sweep's own output for `name` as `<name>.failed.<ext>`.

    A held vendor gets its old evidence copied back over the new sweep, and that
    copy erases the only record of why the probe failed. Files still identical to
    the old evidence were not rewritten by this run and are left for the copy.

    An older run's `.failed.*` files arrive with the old evidence; once this run
    keeps its own, the unchanged copies of those are dropped so the `.failed.*`
    set describes one failure. The originals stay in the old evidence root.
    """
    kept = []
    for new in sorted(target.glob(name + ".*")):
        if new.name.startswith(name + ".failed."):
            continue
        old = source / new.name
        if old.is_file() and filecmp.cmp(old, new, shallow=False):
            continue
        failed = new.with_name(f"{name}.failed.{new.name[len(name) + 1:]}")
        new.replace(failed)
        kept.append(failed)
    if kept:
        names = {path.name for path in kept}
        for stale in target.glob(name + ".failed.*"):
            old = source / stale.name
            if stale.name not in names and old.is_file() and filecmp.cmp(old, stale, shallow=False):
                stale.unlink()
    return kept


def verified(overlay_path: Path, *, required=(), exact=None) -> dict[str, int]:
    """Load an overlay the way dispatch does and count what it verifies per vendor."""
    saved = {key: os.environ.get(key) for key in
             ("OMNILANE_AA_TRANSPORT_OVERLAY", "OMNILANE_AA_OVERLAY_SHA256")}
    os.environ["OMNILANE_AA_TRANSPORT_OVERLAY"] = str(overlay_path)
    os.environ.pop("OMNILANE_AA_OVERLAY_SHA256", None)
    try:
        registry, _ = aa_policy.load_registry(build_overlay.REPO / "config/aa-model-policy.json")
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    counts = {vendor: 0 for vendor in VENDORS}
    stale = set(registry.get("_stale_transport_vendors", []))
    missing = set(required)
    for row in registry["scored_configs"]:
        if row["vendor"] in counts and row["vendor"] not in stale \
                and row["transport_mapping"].get("runtime_verified") is True:
            counts[row["vendor"]] += 1
            missing.discard(row["id"])
            if exact and row["vendor"] in exact and row["id"] not in exact[row["vendor"]]:
                raise aa_policy.PolicyError("unplanned selector gained verification: " + row["id"])
    if missing:
        raise aa_policy.PolicyError("required selectors remain unverified: " + ", ".join(sorted(missing)))
    return counts


def smoke(vendor: str, overlay: dict, overlay_path: Path, timeout: int = 300,
          runner=subprocess.run, *, config_id=None) -> tuple[bool, str]:
    """Dispatch through the runner on the requested selector, or the cheapest by default.

    Explicit repairs and callers with a model context keep their ordinary score ceiling.
    """
    rows = [(build_overlay.ROWS[m["config_id"]], m) for m in overlay["mappings"]
            if build_overlay.ROWS[m["config_id"]]["vendor"] == vendor
            and (config_id is None or m["config_id"] == config_id)
            and not m.get("pending_recheck")
            and (config_id is not None or m["runtime_effort"] or m["selector_type"] == "model_id_encoded_effort"
                 or vendor == "claude")]
    if not rows:
        return False, "no verified mapping to dispatch"
    row, mapping = min(rows, key=lambda pair: (pair[0]["score"], pair[0]["id"]))
    # Asking for a verbatim string reads as prompt injection to small models
    # (claude-haiku-4-5 refused it on 2026-10-03); a fresh sum still proves a live answer.
    left, right = 100 + secrets.randbelow(900), 100 + secrets.randbelow(900)
    expected = str(left + right)
    # Dispatch reloads local.sh before parsing arguments. An explicit overlay
    # argument therefore wins over both that file and the inherited environment.
    caller_bound = config_id is not None or bool(os.environ.get("OMNILANE_AA_CALLER_CONTEXT"))
    authority = ["--target-config", row["id"]] if caller_bound else ["--operator-asserted-human"]
    command = ["bash", str(build_overlay.REPO / "scripts/dispatch.sh"), *authority,
               "--transport-overlay", str(overlay_path),
               "--background", "--single-shot", "--timeout", str(timeout), "--vendor", vendor,
               "--model", mapping["runtime_model"]]
    if mapping["selector_type"] != "model_id_encoded_effort" and mapping["runtime_effort"]:
        command += ["--effort", mapping["runtime_effort"]]
    elif caller_bound:
        # An empty override would inherit the consult lane's effort. The runners
        # interpret the routing table's literal dash as no separate effort flag.
        command += ["--effort", "-"]
    command += ["consult", f"What is {left} plus {right}? Answer with the number only. Do not use tools."]
    env = dict(os.environ, OMNILANE_AA_TRANSPORT_OVERLAY=str(overlay_path))
    env.pop("OMNILANE_AA_OVERLAY_SHA256", None)
    if caller_bound:
        env.pop("OMNILANE_AA_OPERATOR_ASSERTED_HUMAN", None)
    try:
        started = runner(command, capture_output=True, text=True, timeout=120, env=env,
                         stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as error:
        return False, f"dispatch did not start: {error.__class__.__name__}"
    job = started.stdout.strip().splitlines()[-1] if started.stdout.strip() else ""
    if started.returncode != 0 or not job:
        return False, f"dispatch exited {started.returncode}: {started.stderr.strip()[-200:]}"
    home = Path(os.environ.get("OMNILANE_HOME") or Path.home() / ".omnilane")
    directory = home / "jobs" / job
    deadline = time.time() + timeout + 60
    while time.time() < deadline and not (directory / "exit").exists():
        time.sleep(3)
    try:
        code = (directory / "exit").read_text().strip()
        answer = (directory / "out.txt").read_text(errors="replace")
    except OSError:
        return False, f"job {job} did not finish"
    if code != "0" or expected not in answer:
        return False, f"job {job} exited {code} without the expected answer {expected}"
    return True, f"job {job} on {row['id']} answered"


def record_signers(live: Path, overlay: dict, report: dict, wanted: list[str], log) -> int:
    """Operator action: adopt the signer of every executable the overlay already pins.

    An overlay signed before 0.43.0 recorded no signer, so its first drift would
    always stop for an operator. This is that operator decision made ahead of
    time, and only for an executable whose path and hash still match the pin.
    """
    changed = []
    for entry in overlay.get("evidence", []):
        vendor = entry.get("vendor")
        if vendor not in wanted or Path(entry["path"]).name == build_overlay.RUNNERS[vendor]:
            continue
        if report[vendor]["cli_changed"]:
            log(f"omnilane: {vendor}: drifted, so its signer is not adopted; re-sign it instead")
            continue
        facts = cli_provenance.facts(entry["path"])
        if entry.get("codesign") != facts:
            entry["codesign"] = facts
            changed.append(f"{vendor}={facts['signer']}")
    if not changed:
        log("omnilane: every pinned executable already has its signer recorded")
        return EXIT_OK
    backup = live.with_name(live.name + ".before-record-signers-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(live, backup)
    aa_policy.atomic_bytes(live, (json.dumps(overlay, indent=2, ensure_ascii=False) + "\n").encode())
    try:
        verified(live)
    except (aa_policy.PolicyError, OSError, ValueError) as error:
        aa_policy.atomic_bytes(live, backup.read_bytes())
        log(f"omnilane: the overlay stopped loading ({error}); restored {backup}")
        return EXIT_ROLLED_BACK
    log(f"omnilane: recorded signers {', '.join(changed)} (backup {backup})")
    return EXIT_OK


def adhoc_approved(path, channels):
    adhoc = [c for c in channels if c["kind"] == "location" and c["accepts"] == "adhoc"]
    return bool(adhoc and origin_policy.channels_at_location(path, adhoc))


def trust_adhoc(live: Path, overlay: dict, report: dict, wanted: list[str], log) -> int:
    """Operator action: an adhoc executable of this vendor, in its current install
    location, may be re-probed unattended from now on.

    The operator is saying a local step re-signs this CLI on every update, so the
    vendor's team will never be on it. The waiver is bound to the install location
    the overlay pins; a new directory or an unsigned executable still stops.
    """
    changed = []
    channels = []
    for entry in overlay.get("evidence", []):
        vendor = entry.get("vendor")
        if vendor not in wanted or Path(entry["path"]).name == build_overlay.RUNNERS[vendor]:
            continue
        if not entry.get("codesign"):
            log(f"omnilane: {vendor} has no recorded signer to bind the trust to; "
                "run omnilane resign --record-signers first")
            continue
        try:
            data = origin_policy.load()
            existing = data["vendors"].get(vendor, {}).get("channels", [])
            if entry.get("operator_trust") == cli_provenance.TRUST_ADHOC and adhoc_approved(entry["path"], existing):
                continue
        except (origin_policy.OriginError, OSError) as error:
            log(f"omnilane: origin policy rejected ({error}); nothing recorded")
            return EXIT_OPERATOR
        channels.append((vendor, origin_policy._channel("adhoc", entry["path"], {}),
                         recorded_signer(entry), entry["path"]))
        entry["operator_trust"] = cli_provenance.TRUST_ADHOC
        entry["operator_trust_recorded_at"] = datetime.now(timezone.utc).isoformat()
        changed.append(f"{vendor} in {cli_provenance.family(entry['path'])}")
    if not changed:
        log("omnilane: nothing to record; that vendor is already trusted adhoc, or the overlay pins no executable for it")
        return EXIT_OK
    backup = live.with_name(live.name + ".before-trust-adhoc-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(live, backup)
    aa_policy.atomic_bytes(live, (json.dumps(overlay, indent=2, ensure_ascii=False) + "\n").encode())
    try:
        verified(live)
        origin_policy.record_many(channels)
    except (aa_policy.PolicyError, OSError, ValueError) as error:
        aa_policy.atomic_bytes(live, backup.read_bytes())
        log(f"omnilane: the overlay stopped loading ({error}); restored {backup}")
        return EXIT_ROLLED_BACK
    log(f"omnilane: trusting adhoc {', '.join(changed)} (backup {backup})")
    return EXIT_OK


def origin_action(args, report, log):
    """Explicit local operator commands. Never execute the vendor executable."""
    revocation = getattr(args, "revoke_origin", None)
    vendor = (revocation[0] if revocation else getattr(args, "trust_origin", None)
              or getattr(args, "trust_location", None))
    if vendor not in VENDORS:
        log("omnilane: unknown origin vendor; nothing changed")
        return EXIT_OPERATOR
    entry = report[vendor]
    recorded, pinned = entry["recorded_codesign"], entry["recorded_cli_path"]
    try:
        if revocation:
            origin_policy.revoke(vendor, revocation[1], recorded, pinned)
            log(f"omnilane: revoked {vendor} {revocation[1]}; other channels retained")
            return EXIT_OK
        if not entry["cli"]:
            raise origin_policy.OriginError("CLI is not installed")
        current = cli_provenance.facts(entry["cli"])
        kind = current.get("kind")
        if getattr(args, "trust_origin", None):
            if not sys.stdin.isatty():
                raise origin_policy.OriginError("--trust-origin requires an interactive terminal")
            team = getattr(args, "team", None)
            if kind == "developer-id" and current.get("valid") is True:
                if not origin_policy._text(current.get("identifier")):
                    raise origin_policy.OriginError("verified sample has no usable product identifier")
                if team is not None and team != current.get("signer"):
                    raise origin_policy.OriginError("--team differs from the verified sample")
                team = current.get("signer")
            elif kind != "adhoc" or current.get("valid") is not True:
                raise origin_policy.OriginError("trust-origin requires a verified Developer ID or adhoc sample")
            elif current.get("signer") != "adhoc":
                raise origin_policy.OriginError("invalid adhoc facts")
            if not isinstance(team, str) or not cli_provenance.TEAM_ID.fullmatch(team):
                raise origin_policy.OriginError("adhoc samples require an explicit ten-character --team")
            log(f"omnilane: {vendor}: kind={kind}, team={team}, identifier={current.get('identifier')}, "
                f"path={entry['cli']}, Apple-chain={'verified' if kind == 'developer-id' else 'not observed yet'}")
            sample = current if kind == "developer-id" else {"identifier": ""}
            if not sample["identifier"]:
                from verification_status import team_wide_notice
                log("omnilane: " + team_wide_notice(vendor, team))
            if input(f"Trust this source on this host? Type TRUST {vendor} {team}: ").strip() != f"TRUST {vendor} {team}":
                raise origin_policy.OriginError("explicit confirmation not received")
            channel = origin_policy._channel("developer-id", entry["cli"], sample, team=team)
        else:
            if kind not in ("script", "no-platform-signature") or entry["cli_changed"] or not pinned:
                raise origin_policy.OriginError("trust-location requires the unchanged pinned script or native non-macOS executable; "
                                               f"review it, then run omnilane resign --approve {vendor} first")
            channel = origin_policy._channel(kind, pinned, current)
        origin_policy.record(vendor, channel, recorded, pinned)
        log(f"omnilane: recorded {vendor} {channel['kind']} channel; probe evidence is unchanged")
        return EXIT_OK
    except (origin_policy.OriginError, OSError, EOFError) as error:
        log(f"omnilane: origin command refused: {error}; no executable was run")
        return EXIT_OPERATOR


NOT_INSTALLED_MESSAGE = "omnilane: {vendor}: not installed; skipped / 沒有安裝，略過"


def skip_not_installed(vendor, entry, log=None):
    """Describe an absent CLI without collecting signature facts or source advice."""
    if entry["cli"]:
        return False
    entry.update(codesign={}, origin_channels=[], origin_allowed=False,
                 origin_reason="cli-not-installed")
    if log is not None:
        log(NOT_INSTALLED_MESSAGE.format(vendor=vendor))
    return True


def origin_status(report):
    for vendor, entry in report.items():
        if skip_not_installed(vendor, entry):
            continue
        current = cli_provenance.facts(entry["cli"])
        entry["codesign"] = current
        try:
            channels = origin_policy.channels_for(vendor, entry["recorded_codesign"], entry["recorded_cli_path"])
            # Implicit channels are derived on demand; do not display a synthetic
            # approval timestamp or make identical read-only checks look changed.
            entry["origin_channels"] = [{key: value for key, value in channel.items() if key != "approved_at"}
                                        for channel in channels]
        except (origin_policy.OriginError, OSError):
            entry["origin_channels"] = []
            entry["origin_policy_error"] = True
        allowed, reason = origin_policy.gate(vendor, entry["recorded_codesign"], entry["recorded_cli_path"],
                                             current, entry["cli"])
        entry["origin_reason"] = reason
        entry["origin_allowed"] = allowed


def public_summary(value):
    if isinstance(value, dict):
        return {key: (item[:16] if "sha256" in key and isinstance(item, str) else public_summary(item))
                for key, item in value.items()}
    if isinstance(value, list):
        return [public_summary(item) for item in value]
    return value


def inspect_pinned_cli(overlay, entry, reusing):
    """Check the signing identity and any pinned version before declaring a vendor current."""
    if not entry["cli"] or entry["cli_changed"]:
        return
    pin = resign_plan.source_pin(overlay, entry["vendor"], entry["cli"])
    # Legacy pins lack an explicit version and can predate signature channels.
    # Preserve their ordinary continuity rules. Rebinding proofs across a
    # snapshot or resuming an interrupted run always requires a fresh comparison.
    if not pin.get("codesign") or not (pin.get("cli_version") or reusing):
        return
    actual = entry.get("codesign") or cli_provenance.facts(entry["cli"])
    entry["codesign"] = actual
    if actual != pin["codesign"]:
        reason = "the executable signer changed"
    elif pin.get("cli_version"):
        okay, version = canary(entry["cli"])
        entry["canary"] = {"ok": okay, "detail": version}
        if okay and pin["cli_version"] == version:
            return
        reason = "the pinned CLI version changed" if okay else "the pinned CLI version could not be confirmed"
    else:
        return
    entry.update(cli_changed=True, drifted=True, only_missing=False, snapshot_only=False)
    entry["reasons"].append(reason)
    if "stale" in entry:
        entry["stale"] = True


def load_host_configuration(*, inherit_overlay: bool = True) -> tuple[str, dict]:
    """Load dispatch's shell configuration and resolve binaries before reading an overlay."""
    common = Path(build_overlay.__file__).with_name("common.sh")
    home = Path(os.environ.get("OMNILANE_HOME") or Path.home() / ".omnilane")
    environment = dict(os.environ)
    if not inherit_overlay:
        # Installation must prove that local.sh persists the assignment, not
        # merely echo an overlay inherited from the process performing setup.
        environment.pop("OMNILANE_AA_TRANSPORT_OVERLAY", None)
        environment.pop("OMNILANE_AA_OVERLAY_SHA256", None)
    try:
        result = subprocess.run(
            ["bash", "-euo", "pipefail", "-c",
             'source "$1" >&2; printf "%s" "${OMNILANE_AA_TRANSPORT_OVERLAY:-}"',
             "omnilane-resign-config", str(common)],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True, env=environment,
        )
        return result.stdout, current_anchors() if result.stdout else {}
    except (OSError, subprocess.CalledProcessError) as error:
        detail = (error.stderr or f"shell exited {error.returncode}") \
            if isinstance(error, subprocess.CalledProcessError) else str(error)
        raise RuntimeError(f"cannot load host configuration {common} ({home / 'local.sh'}): "
                           + " ".join(detail.splitlines())) from None


def retain_held(staged: dict, overlay: dict, keep: list[str],
                held: dict[str, str], checked_at: str, *, invalidated=()) -> dict[str, dict]:
    """Carry verified contracts forward; only repeated CLI absence retires them."""
    import transport_compat as compat
    status = {}
    source_rows, source, _ = ({}, None, None)
    cross_snapshot = overlay.get("snapshot_id") != staged.get("snapshot_id")
    if cross_snapshot:
        try:
            source_rows, source, _ = compat.source_rows(overlay, build_overlay.REGISTRY)
        except aa_policy.PolicyError:
            pass

    def row_vendor(entry: dict) -> str | None:
        # A row the registry dropped since the overlay was signed has no vendor
        # to file it under and nothing left to dispatch to.
        return build_overlay.ROWS.get(entry.get("config_id"), {}).get("vendor")

    for vendor in keep:
        old = [m for m in overlay.get("mappings", [])
               if m["identity"]["vendor"] == vendor and m.get("config_id") in build_overlay.ROWS]
        original_ids = {m["config_id"] for m in old}
        old = [m for m in old if m["config_id"] not in invalidated]
        if cross_snapshot:
            old = [m for m in old if m["config_id"] in source_rows and compat.equivalent(
                source_rows[m["config_id"]], build_overlay.ROWS[m["config_id"]], source)]
        mark = None
        removed = False
        if vendor in held and old:
            previous = old[0].get("pending_recheck", {})
            mark = {"reason": held[vendor], "at": checked_at,
                    "consecutive_runs": previous.get("consecutive_runs", 0) + 1}
            removed = (mark["consecutive_runs"] >= 2
                       and mark["reason"] == previous.get("reason") == "CLI not found")
            status[vendor] = {"removed": removed, **mark}
        saved = [] if removed else [
            {**m, "pending_recheck": mark} if mark else dict(m) for m in old]
        # Kept mappings retain original proof references, not newly probed pins.
        if staged.get("schema_version") == 2 and saved:
            target_entry = next(e for e in staged["evidence"] if not e.get("vendor"))
            original = next(e for e in overlay["evidence"] if not e.get("vendor"))
            target_path = Path(target_entry["path"])
            manifest = json.loads(target_path.read_text())
            previous = json.loads(Path(original["path"]).read_text())["probe_runs"]
            for mapping in saved:
                cid = mapping["config_id"]
                files = previous[cid]
                descriptor = json.loads(Path(files["json"]["path"]).read_text())
                mapping.update(compat.provenance(build_overlay.ROWS[cid], staged["snapshot_id"],
                                                  files, descriptor))
                manifest["probe_runs"][cid] = files
                manifest.get("failed_probe_runs", {}).pop(cid, None)
            if target_path != Path(original["path"]):
                target_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
                target_entry["sha256"] = sha256(target_path)
        staged["mappings"] = [m for m in staged["mappings"]
                              if m["identity"]["vendor"] != vendor] + saved
        staged["evidence"] = [e for e in staged["evidence"]
                              if e.get("vendor") != vendor]
        if not removed:
            staged["evidence"] += [e for e in overlay["evidence"]
                                   if e.get("vendor") == vendor]
        staged["unproven"] = [u for u in staged.get("unproven", [])
                              if row_vendor(u) != vendor]
        staged["unproven"] += [u for u in overlay.get("unproven", [])
                               if row_vendor(u) == vendor]
        retained_ids = {m["config_id"] for m in old}
        staged["unproven"] += [dict(config_id=cid, verdict_reason=INVALIDATED_REASON if cid in invalidated
                                    else "request contract changed",
                                    observed_model=None, probed_at=None)
                                for cid in sorted(original_ids - retained_ids)]
        if removed:
            staged["unproven"] += [
                {"config_id": m["config_id"], "verdict_reason": "vendor CLI not installed",
                 "observed_model": None, "probed_at": None} for m in old]
    return status


def install_pending(live: Path, overlay: dict, held: dict[str, str],
                    root: Path, checked_at: str, log, *, invalidated=()) -> tuple[int, dict]:
    """Metadata-only transaction when no vendor could finish; never rebuild probes."""
    staged = json.loads(json.dumps(overlay))
    status = retain_held(staged, overlay, list(held), held, checked_at,
                         invalidated=invalidated)
    # A metadata-only run preserves existing array order and all evidence bytes.
    by_id = {m["config_id"]: m for m in staged["mappings"]}
    staged["mappings"] = [by_id[m["config_id"]] for m in overlay["mappings"]
                          if m["config_id"] in by_id]
    removed = {v for v, mark in status.items() if mark["removed"]}
    staged["evidence"] = [e for e in overlay["evidence"] if e.get("vendor") not in removed]
    known = {u["config_id"] for u in overlay.get("unproven", [])}
    new = [u for u in staged["unproven"] if u["config_id"] not in known]
    if "unproven" in overlay or new:
        staged["unproven"] = overlay.get("unproven", []) + new
    else:
        staged.pop("unproven", None)
    if staged == overlay:
        return EXIT_OK, status
    root.mkdir(parents=True, exist_ok=True)
    path = root / "transport-contracts.local.json"
    path.write_text(json.dumps(staged, indent=2, ensure_ascii=False) + "\n")
    try:
        verified(path)
    except (aa_policy.PolicyError, OSError, ValueError) as error:
        log(f"omnilane: pending overlay does not load ({error}); live overlay untouched")
        return EXIT_ROLLED_BACK, {}
    backup = live.with_name(live.name + f".before-{root.name}")
    shutil.copy2(live, backup)
    aa_policy.atomic_bytes(live, path.read_bytes())
    log(f"omnilane: updated pending mappings only (backup {backup}); no probe rebuild")
    return EXIT_OK, status


@contextlib.contextmanager
def resign_lock(live: Path):
    """Yield None when this run holds the host's resign lock, else the holder's pid text.

    Each run builds its staged overlay from the live one it read at the start and
    installs it minutes later, so a concurrent run would overwrite the other's result.
    """
    fd = os.open(live.with_name(live.name + ".resign.lock"), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield os.pread(fd, 32, 0).decode(errors="replace").strip() or "unknown"
            return
        os.ftruncate(fd, 0)
        os.pwrite(fd, f"{os.getpid()}\n".encode(), 0)
        yield None
    finally:
        os.close(fd)


def readiness_line(summary):
    """One plain-language line: which vendors dispatch now, which wait, which are absent."""
    counts = _mapping_counts(summary)
    if counts is None:
        return None
    attention = {item["vendor"]: item["reason"] for item in summary.get("attention", [])}
    missing = [v for v in VENDORS if attention.get(v) == "cli-not-installed"]
    pending = [v for v in VENDORS if v in attention and v not in missing]
    ready = [v for v in VENDORS if counts.get(v) and v not in attention]
    optional = [v for v in missing if not counts.get(v)]
    vanished = [v for v in missing if counts.get(v)]

    def rows(vendor, zh=False):
        return f"{vendor}（{counts[vendor]} 列）" if zh else f"{vendor} ({counts[vendor]} rows)"

    en = ["ready to dispatch: " + (", ".join(rows(v) for v in ready) or "none")]
    zh = ["可派工：" + ("、".join(rows(v, True) for v in ready) or "無")]
    if pending:
        en.append("needs attention (see above): " + ", ".join(pending))
        zh.append("待處理（見上方）：" + "、".join(pending))
    if vanished:
        en.append("CLI missing but previously verified: " + ", ".join(vanished))
        zh.append("先前驗證過但 CLI 不見了：" + "、".join(vanished))
    if optional:
        en.append("not installed (optional): " + ", ".join(optional))
        zh.append("未安裝（選用）：" + "、".join(optional))
    return "omnilane: " + "; ".join(en) + " / " + "；".join(zh)


def _mapping_counts(summary):
    after = summary.get("verified", {}).get("after") if isinstance(summary.get("verified"), dict) else None
    if isinstance(after, dict):
        return {v: after.get(v, 0) for v in VENDORS}
    live = summary.get("live_overlay")
    if not live:
        return None
    try:
        return verified(Path(live))
    except (OSError, ValueError, KeyError, TypeError, aa_policy.PolicyError):
        return None


def finish_resign(args, code, log):
    """Publish one consistent result for interactive, JSON and daily consumers."""
    from verification_status import attention
    summary = getattr(args, "status_summary", None)
    if summary is None:
        return code
    summary.setdefault("installed", False)
    summary["exit_code"] = code
    summary["attention"] = [] if getattr(args, "reprobe_selector", None) is not None else attention(code, summary)
    for item in summary["attention"]:
        log(f"{item['vendor']}: {item['reason']}. Next: {item['next_command']}")
    if summary["installed"]:
        log("omnilane: installed: true" + ("; some rows are still outstanding" if summary["attention"] else ""))
        line = readiness_line(summary)
        if line:
            log(line)
    if summary.get("sweep_root"):
        (Path(summary["sweep_root"]) / "resign-report.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2, default=str) + "\n")
    if args.json:
        print(json.dumps(public_summary(summary), ensure_ascii=False, indent=2, default=str))
    return code


def overlay_configuration(content, live):
    """Append an idempotent override without parsing or removing user shell code."""
    assignment = "export OMNILANE_AA_TRANSPORT_OVERLAY=" + shlex.quote(str(live))
    if content == assignment + "\n" or content.endswith("\n" + assignment + "\n"):
        return content
    return content + ("\n" if content and not content.endswith("\n") else "") + assignment + "\n"


def resign(args, log=print) -> int:
    if getattr(args, "init", False):
        if getattr(args, "daily", False) or not sys.stdin.isatty():
            log("omnilane: --init requires a human operator in an interactive terminal; it cannot run unattended or with --daily")
            return EXIT_UNCONFIGURED
    try:
        overlay_env, anchors = load_host_configuration()
    except RuntimeError as error:
        log(f"omnilane: {error}")
        return EXIT_HOST_CONFIG
    if getattr(args, "init", False):
        from resign_init import initialize
        return finish_resign(args, initialize(args, overlay_env, log), log)
    if not overlay_env:
        log("omnilane: no transport overlay is configured (OMNILANE_AA_TRANSPORT_OVERLAY); "
            "Next: omnilane resign --init (human operator in a desktop terminal).")
        return EXIT_UNCONFIGURED
    live = Path(overlay_env).expanduser()
    if args.check:
        return finish_resign(args, _resign(args, live, anchors, log), log)
    # An unreadable overlay is a host error that must leave nothing behind, so
    # check it before creating the lock file next to it; _resign reads it again
    # under the lock.
    try:
        json.loads(live.read_text())
    except (OSError, ValueError) as error:
        log(f"omnilane: cannot read the live overlay {live}: {error}")
        return EXIT_HOST_CONFIG
    with resign_lock(live) as holder:
        if holder is not None:
            log(f"omnilane: another omnilane resign is already running on this host (pid {holder}); "
                "run this one after it finishes, so neither install overwrites the other")
            return EXIT_BUSY
        return finish_resign(args, _resign(args, live, anchors, log), log)


def full_vendors(args, wanted):
    """--full applies to every selected vendor; callers may name a subset."""
    value = getattr(args, "full", False)
    if isinstance(value, (list, tuple, set)):
        return set(value) & set(wanted)
    return set(wanted) if value else set()


def carry_tool_changes(args, live, overlay, report, anchors, wanted, transition, log):
    """Re-pin changed tools of an approved source without a model request.

    Returns None when nothing was carried, an exit code on failure, or the new
    overlay with its bytes. --check computes the same result in memory only.
    """
    full = full_vendors(args, wanted)
    vendors, new = {}, overlay
    for vendor in wanted:
        entry = report[vendor]
        why = None if vendor in full else tool_carry.reason(vendor, entry, not transition)
        if not why:
            continue
        allowed, _ = gate(entry, vendor in (args.approve or []))
        if not allowed:
            continue  # Held below with the source guidance it already prints.
        known = entry.get("canary")
        alive, detail = (known["ok"], known["detail"]) if known else canary(entry["cli"])
        entry["canary"] = {"ok": alive, "detail": detail}
        if not alive:
            continue
        if not args.check and entry["cli_changed"] and vendor in (args.approve or []) \
                and entry.get("origin_reason") != "origin-approved":
            try:
                origin_policy.preserve_before_override(vendor, entry["recorded_codesign"],
                                                       entry["recorded_cli_path"])
            except (origin_policy.OriginError, OSError) as error:
                log(f"omnilane: cannot preserve prior source channels ({error}); live overlay untouched")
                return EXIT_ROLLED_BACK
        new = tool_carry.repin(new, vendor, entry, anchors[vendor], why, detail if entry["cli_changed"] else
                               resign_plan.source_pin(overlay, vendor, entry["cli"]).get("cli_version"))
        vendors[vendor] = dict(reason=why, config_ids=new[tool_carry.KEY][vendor]["config_ids"],
                               real_requests=0)
    if not vendors:
        return None
    data = tool_carry.dump(new)
    for vendor, item in vendors.items():
        log(f"omnilane: {vendor}: {item['reason']} under an approved source; "
            f"{'would re-pin' if args.check else 're-pinned'} {len(item['config_ids'])} verified row(s) "
            "without probing (0 real requests); they stay dispatchable, pending dispatch confirmation "
            "/ 沿用自前一版工具、待派工確認")
    if args.check:
        return dict(overlay=new, bytes=live.read_bytes(), vendors=vendors)
    backup = live.with_name(live.name + ".before-carry-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(live, backup)
    previous = live.read_bytes()
    aa_policy.atomic_bytes(live, data)
    try:
        verified(live)
    except (aa_policy.PolicyError, OSError, ValueError, KeyError, TypeError) as error:
        aa_policy.atomic_bytes(live, previous)
        log(f"omnilane: the re-pinned overlay does not load ({error}); previous overlay restored")
        return EXIT_ROLLED_BACK
    log(f"omnilane: re-pinned {live} (backup {backup})")
    return dict(overlay=new, bytes=data, vendors=vendors)


def reprobe_selector(args, live, original, overlay, anchors, report, log):
    """An explicit one-row repair under the normal host-local resign lock."""
    import selector_reprobe
    vendor, = args.vendor
    cid = args.reprobe_selector
    summary = args.status_summary
    summary["reprobe_selector"] = cid

    def host_unchanged():
        entry = report[vendor]
        okay, reason = gate(entry, approved=False)
        if not okay:
            raise selector_reprobe.Ineligible(f"signer gate refused: {reason}")
        if entry["cli_changed"]:
            raise selector_reprobe.Ineligible("CLI path, version or signer changed; ordinary resign is required")
        if overlay.get("snapshot_id") != build_overlay.REGISTRY["snapshot"]["id"]:
            raise selector_reprobe.Ineligible("registry snapshot changed; ordinary resign is required first")
        pins = {Path(e["path"]): e for e in overlay["evidence"] if e.get("vendor") == vendor}
        current = current_anchors()[vendor]
        for kind in ("cli", "runner"):
            filepath = current[kind]
            if (not filepath or filepath != anchors[vendor][kind] or filepath not in pins
                    or sha256(filepath) != pins[filepath]["sha256"]):
                raise selector_reprobe.Ineligible("executable or runner pin changed; resolve the normal signer check first")
        recorded = pins[current["cli"]].get("codesign") or {}
        facts = cli_provenance.facts(current["cli"])
        if (facts.get("kind") in (None, "unsigned", "invalid", "unverifiable")
                or any(facts.get(k) != recorded.get(k) for k in ("kind", "signer", "identifier", "valid"))):
            raise selector_reprobe.Ineligible("signer changed; resolve the normal signer check first")

    try:
        before = verified(live)
        host_unchanged()
        entry, source, minimum = selector_reprobe.select(overlay, vendor, cid)
    except selector_reprobe.Ineligible as error:
        log(f"omnilane: {cid}: {error}; no probe started")
        return EXIT_OPERATOR
    except (OSError, ValueError, KeyError, TypeError) as error:
        log(f"omnilane: host or existing evidence failed validation ({error}); no probe started")
        return EXIT_HOST_CONFIG

    okay, version_before_probe = canary(report[vendor]["cli"])
    if not okay:
        log(f"omnilane: {vendor} version check failed ({version_before_probe}); no probe started")
        return EXIT_OPERATOR
    report[vendor].update(resign_plan.request_budget(vendor, 1, True, single=True))
    log(resign_plan.budget_line(vendor, report[vendor]))
    if args.check:
        return EXIT_DRIFT
    home = Path(os.environ.get("OMNILANE_HOME") or Path.home() / ".omnilane")
    evidence_dir = home / "transport-evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=evidence_dir, prefix="resign-selector-"))
    summary["sweep_root"] = str(root)
    log(f"omnilane: re-probing {cid}; evidence: {root}")
    backup = live.with_name(live.name + ".before-" + root.name)
    try:
        shutil.copytree(source / "evidence", root / "evidence")
        verdict = selector_reprobe.run_probe(vendor, entry, root, minimum, log)
        summary["reprobe_reason"] = probe_failure.public_reason(verdict[1])
        if verdict[0] != "pass":
            log(f"omnilane: {cid} remains unverified: {summary['reprobe_reason']}; evidence: {root}")
            return EXIT_OPERATOR
        path, staged = selector_reprobe.build_candidate(overlay, source, root, cid)
        after = verified(path)
        for other_vendor in VENDORS:
            probe_failure.failed_probes(staged, other_vendor)
        summary["verified"] = {"before": before, "after": after}
        if after != dict(before, **{vendor: before[vendor] + 1}):
            raise ValueError("expected exactly one more dispatchable selector")
        host_unchanged()
        probe_failure.pinned_failures(overlay)
        if live.read_bytes() != original:
            raise ValueError("live overlay changed during probe")
        installed = path.read_bytes()
        shutil.copy2(live, backup)
        summary["backup"] = str(backup)
        if backup.read_bytes() != original or live.read_bytes() != original:
            raise ValueError("live overlay changed before installation")
        okay, detail = smoke(vendor, staged, path, config_id=cid)
        summary["smoke"] = {vendor: {"ok": okay, "detail": detail}}
        if live.read_bytes() != original or path.read_bytes() != installed:
            raise ValueError(f"preserved a concurrent change; original is at {backup}")
        if not okay:
            raise ValueError("staged dispatch failed: " + detail)
        host_unchanged()
        if (canary(report[vendor]["cli"]) != (True, version_before_probe)
                or verified(path, required=(cid,)) != after or live.read_bytes() != original
                or path.read_bytes() != installed):
            raise ValueError("host or evidence changed during dispatch")
        aa_policy.atomic_bytes(live, installed)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        log(f"omnilane: {cid}: {error}; evidence: {root}")
        return EXIT_ROLLED_BACK
    summary["installed"] = True
    for failures in (report[vendor].get("deterministic_failures", {}),
                     summary.get("deterministic_failures", {}).get(vendor, {})):
        failures.pop(cid, None)
    log(f"omnilane: {cid} verified; exact-selector dispatch passed; backup: {backup}")
    return EXIT_OK


def confirm_plan(vendor, plan, live, original, entry):
    if live.read_bytes() != original:
        raise ValueError("the live overlay changed during verification")
    anchors = current_anchors()[vendor]
    facts = cli_provenance.facts(anchors["cli"]) if anchors["cli"] else {}
    identity = resign_checkpoint.binding(vendor, live, hashlib.sha256(original).hexdigest(),
        anchors, facts, plan.version, entry["recorded_codesign"], entry["recorded_cli_path"])
    if not identity or identity != plan.checkpoint.identity:
        raise ValueError(f"{vendor} verification inputs changed during the sweep")
    # Execute --version only after rechecking the executable and signer.
    if canary(str(anchors["cli"])) != (True, plan.version):
        raise ValueError(f"{vendor} version changed during the sweep")
    if plan.saved != plan.checkpoint.validated(plan.saved, {}):
        raise ValueError(f"{vendor} checkpoint changed or expired during verification")


def save_passes(plans, sweeps, root, live, original, report, log, *, preserve=False):
    for vendor, result in sweeps.items():
        plan = plans[vendor]
        fresh = plan.fresh.intersection(result["passed"])
        if not fresh or not plan.checkpoint.identity:
            continue
        try:
            confirm_plan(vendor, plan, live, original, report[vendor])
            resign_plan.remember_version(root, vendor, fresh, report[vendor]["cli"],
                                         plan.cli_digest, plan.version, plan.checkpoint.identity)
            plan.checkpoint.save(root, fresh, plan.saved, preserve=preserve)
        except (OSError, ValueError, KeyError, TypeError) as error:
            log(f"omnilane: could not checkpoint {vendor} proofs ({error}); a later retry may need more probes")


def _resign(args, live: Path, anchors, log) -> int:
    try:
        original = live.read_bytes()
        overlay = json.loads(original)
    except (OSError, ValueError) as error:
        log(f"omnilane: cannot read the live overlay {live}: {error}")
        return EXIT_HOST_CONFIG
    try:
        carry_proofs = {}
        transition = overlay.get("snapshot_id") != build_overlay.REGISTRY["snapshot"]["id"]
        report = detect(overlay, anchors, carry_proofs=carry_proofs) if transition else detect(overlay, anchors)
    except (OSError, ValueError, KeyError, TypeError) as error:
        log(f"omnilane: failed probe evidence did not validate ({error}); live overlay untouched. "
            + recovery_guidance(build_overlay.REPO, live))
        return EXIT_HOST_CONFIG
    wanted = list(dict.fromkeys(args.vendor or VENDORS))
    if args.record_signers:
        return record_signers(live, overlay, report, wanted, log)
    if args.trust_adhoc:
        return trust_adhoc(live, overlay, report, args.trust_adhoc, log)
    if any(getattr(args, name, None) for name in ("trust_origin", "trust_location", "revoke_origin")):
        try:
            verified(live)
        except (aa_policy.PolicyError, OSError, ValueError, KeyError, TypeError):
            log("omnilane: live overlay is invalid; source approval was not recorded")
            return EXIT_HOST_CONFIG
        return origin_action(args, report, log)
    if args.check:
        origin_status(report)
        for vendor in wanted:
            entry = report[vendor]
            entry.update(resign_plan.request_budget(vendor, 0, False))
            if skip_not_installed(vendor, entry, log):
                continue
            log(f"omnilane: {vendor}: kind={entry['codesign'].get('kind')}, "
                f"channels={json.dumps(entry['origin_channels'])}")
            from verification_status import team_wide_notices
            for notice in team_wide_notices(vendor, entry["origin_channels"]):
                log("omnilane: " + notice)
            if entry["cli_changed"] and not entry["origin_allowed"]:
                from verification_status import origin_guidance, first_time_vendor
                guidance = origin_guidance(vendor, entry["origin_reason"], entry["codesign"],
                                           first_time=first_time_vendor(entry))
                log(guidance["message"] + " / " + guidance["message_zh_tw"])
    home = Path(os.environ.get("OMNILANE_HOME") or Path.home() / ".omnilane")
    checkpoint_vendors = {v for v in wanted if (home / ("resign-checkpoint-" + v + ".json")).is_file()}
    for vendor in wanted:
        entry = report[vendor]
        inspect_pinned_cli(overlay, entry, entry["drifted"] and (transition or vendor in checkpoint_vendors))
    carried = carry_tool_changes(args, live, overlay, report, anchors, wanted, transition, log)
    if isinstance(carried, int):
        return carried
    if carried:
        overlay, original = carried["overlay"], carried["bytes"]
        carry_proofs = {}
        report = detect(overlay, anchors, carry_proofs=carry_proofs) if transition else detect(overlay, anchors)
        for vendor in wanted:
            entry = report[vendor]
            inspect_pinned_cli(overlay, entry, entry["drifted"] and (transition or vendor in checkpoint_vendors))
            if vendor in carried["vendors"]:
                entry["carried_from_tool"] = carried["vendors"][vendor]
        if args.check:
            origin_status(report)
            for vendor in wanted:
                report[vendor].update(resign_plan.request_budget(vendor, 0, False))
    for vendor in sorted(full_vendors(args, wanted)):
        entry = report[vendor]
        if entry["cli"]:
            entry.update(drifted=True, only_missing=False, snapshot_only=False)
            entry["reasons"].append("operator requested a full re-verification (--full)")
    for line in dispatch_confirmation.describe(dispatch_confirmation.status(overlay)):
        log(line)
    drifted = [vendor for vendor in wanted if report[vendor]["drifted"]]
    summary = {"host": overlay.get("host"), "checked_at": datetime.now(timezone.utc).isoformat(),
               "live_overlay": str(live), "live_sha256": hashlib.sha256(original).hexdigest(), "vendors": report}
    deterministic = {v: report[v]["deterministic_failures"] for v in wanted if report[v].get("deterministic_failures")}
    if deterministic:
        summary["deterministic_failures"] = deterministic
    args.status_summary = summary
    if getattr(args, "reprobe_selector", None) is not None:
        return reprobe_selector(args, live, original, overlay, anchors, report, log)
    if not drifted and carried and args.check:
        log("omnilane: run `omnilane resign` to re-pin the changed tool (0 real requests)")
        return EXIT_DRIFT
    if not drifted:
        try:
            verified(live)
        except (aa_policy.PolicyError, OSError, ValueError, KeyError, TypeError):
            log("omnilane: local transport evidence did not validate; run omnilane doctor "
                "to inspect the source and files before re-verifying")
            return EXIT_HOST_CONFIG
        log("omnilane: transport overlay matches what the runners execute; nothing to re-sign")
        return EXIT_OK
    for vendor in drifted:
        label = "drifted"
        if report[vendor].get("pending_count") and not report[vendor]["stale"]:
            label = "partially re-signed" if report[vendor]["verified_count"] else "pending re-check"
        log(f"omnilane: {vendor} {label}: " + "; ".join(report[vendor]["reasons"]))
    # The retry flag only bypasses the cost cooldown, never the signer gate.
    interactive = sys.stdin.isatty() and not getattr(args, "daily", False)
    immediate = getattr(args, "retry_failed", False) or interactive
    deferred = {}
    plans = {}
    for vendor in drifted:
        pending_rows = selector_recheck.pending_rows(overlay, vendor)
        if args.check and not isinstance(report[vendor]["failed_environment"], dict):
            # Legacy status summaries can record a count without identifying
            # a single eligible row. They cannot authorize a probe budget.
            report[vendor].update(cooldown={}, retry_failed=[])
            continue
        cooling = resign_plan.cooldowns(report[vendor], pending_rows, interactive, immediate)
        if cooling:
            deferred[vendor] = cooling
            retry_hint = (f"run `omnilane resign --vendor {vendor}` in an interactive terminal to retry now"
                          if set(cooling) & set(pending_rows) else
                          f"run `omnilane resign --retry-failed --vendor {vendor}` to retry now")
            log(f"omnilane: {vendor}: {len(cooling)} failed configuration(s) deferred by the "
                "20-hour non-interactive retry cooldown or provider reset time; "
                + retry_hint)
    if not args.check and any(report[vendor]["failed_environment"] for vendor in drifted):
        try:
            verified(live)
        except (aa_policy.PolicyError, OSError, ValueError, KeyError, TypeError) as error:
            log(f"omnilane: local transport evidence did not validate ({error}); live overlay untouched")
            return EXIT_HOST_CONFIG
    proceed, held = [], []
    hold_reasons, pending = {}, {}
    installed = False
    for vendor in drifted:
        entry = report[vendor]
        pin = resign_plan.source_pin(overlay, vendor, entry["cli"])
        if entry["only_missing"] and not (entry["unprobed"] or entry["retry_failed"] or entry["expired"]
                                         or args.allow_shrink and entry.get("pending_count")):
            continue
        allowed, reason = gate(entry, vendor in (args.approve or []))
        entry["gate"] = {"allowed": allowed, "reason": reason}
        detail = ""
        if allowed and (not args.check or entry["snapshot_only"] or pin.get("cli_version") or vendor in checkpoint_vendors):
            known = entry.get("canary")
            alive, detail = (known["ok"], known["detail"]) if known else canary(entry["cli"])
            entry["canary"] = {"ok": alive, "detail": detail}
            allowed, reason = (allowed, reason) if alive else (False, f"canary failed: {detail}")
        if allowed:
            plans[vendor] = resign_plan.plan(vendor, entry, overlay, anchors[vendor], live,
                summary["live_sha256"], home, detail, carry_proofs, args.no_smoke)
            if args.no_smoke and ("changed_request_contracts" in entry or plans[vendor].saved):
                entry.update(resign_plan.request_budget(vendor, 0, False))
                log(f"omnilane: {vendor}: snapshot carry-forward and resumed evidence require a smoke dispatch")
                return EXIT_OPERATOR
        (proceed if allowed else held).append(vendor)
        if not allowed:
            hold_reasons[vendor] = ("CLI not found" if not report[vendor]["cli"] else
                                    "canary failed" if report[vendor].get("canary", {}).get("ok") is False
                                    else "signer gate refused")
        if not args.check:
            log(f"omnilane: {vendor}: {'re-probing' if allowed else 'NOT re-signing'} - {reason}")

    for vendor in proceed:
        log(resign_plan.budget_line(vendor, report[vendor]))
    if args.check:
        selector_pending = selector_recheck.partial_summary(
            overlay, {v: report[v].get("verified_count", 0) for v in VENDORS}, wanted)
        if selector_pending:
            summary["selector_pending"] = selector_pending
            summary["partially_re_signed"] = {v: state for v, state in selector_pending.items()
                                               if state["verified_count"] and not report[v]["stale"]}
        log("omnilane: run `omnilane resign` to re-probe and re-sign")
        return (EXIT_PARTIAL if all(report[v].get("pending_count") and not report[v]["stale"]
                                    and report[v]["verified_count"]
                                    and not report[v]["unprobed"] and not report[v]["expired"]
                                    and not report[v]["mapping_pending"]
                                    and not selector_recheck.has_unretained(
                                        report[v]["failed_environment"], report[v].get("pending_selectors", {}))
                                    for v in drifted) else EXIT_DRIFT)

    sweep_id = "resign-" + datetime.now().strftime("%Y%m%d-%H%M%S")
    if (home / "transport-evidence" / sweep_id).exists():
        sweep_id += "-" + os.urandom(2).hex()  # two runs in one second
    root = home / "transport-evidence" / sweep_id
    outcome = EXIT_OK
    invalidated = {cid for entry in report.values() for cid in entry.get("invalidated_evidence", [])}
    engine_reprobe_ids = {cid for entry in report.values()
                          for cid in entry.get("engine_reprobe_ids", [])}
    stale_proofs = invalidated | engine_reprobe_ids
    if proceed:
        source = previous_root(overlay)
        if source is None or not (source / "evidence").is_dir() and not stale_proofs:
            summary.update(held=proceed + held, evidence_missing=True)
            log("omnilane: the live overlay's probe evidence is gone; a full sweep is needed "
                "(scripts/lib/probe_sweep.py --root NEW, then build_overlay.py --root NEW)")
            return EXIT_OPERATOR
        root.mkdir(parents=True)
        if (source / "evidence").is_dir():
            shutil.copytree(source / "evidence", root / "evidence")
        else:
            (root / "evidence").mkdir()
        # Never let build_overlay re-hash damaged bytes into fresh authority,
        # including rows belonging to a vendor not selected for this re-sign.
        # Moving only staged copies preserves the live evidence for rollback.
        for cid in sorted(stale_proofs):
            name = build_overlay.PROVEN[cid][2]
            for suffix in ("json", "stdout", "stderr", "rollout", "cli_log"):
                path = root / "evidence" / f"{name}.{suffix}"
                if path.exists():
                    saved = root / "invalidated-before"
                    saved.mkdir(exist_ok=True)
                    path.rename(saved / path.name)
        shutil.copy2(live, root / "live-overlay.BEFORE.json")
        sweeps = {}
        for vendor in proceed:
            try:
                sweeps[vendor] = plans[vendor].run(root, vendor, report[vendor], invalidated, immediate, log)
            except (OSError, subprocess.SubprocessError, KeyboardInterrupt):
                save_passes(plans, {**sweeps, vendor: {"passed": plans[vendor].observed}},
                            root, live, original, report, log)
                raise
            except (ValueError, TypeError, KeyError) as error:
                log(f"omnilane: staged selector evidence failed validation ({error}); live overlay untouched")
                return EXIT_ROLLED_BACK
        summary.update(sweeps=sweeps, sweep_root=str(root))
        unfinished = [vendor for vendor, result in sweeps.items() if result["outcome"] != "done"]
        interrupted = [v for v in unfinished if plans[v].saved or sweeps[v]["passed"]]
        for vendor in unfinished:
            log(f"omnilane: {vendor}: {sweeps[vendor]['outcome']} - {sweeps[vendor]['detail']}")
        for vendor, result in sweeps.items():
            if vendor in unfinished:
                continue
            try:
                environmental, conclusive = selector_recheck.regressions(
                    root, overlay, vendor, result,
                    expired=set(report[vendor]["expired"]) | stale_proofs,
                    deferred=report[vendor]["cooldown"])
                probe_failure.validate_retry_results(root, vendor, list(environmental), result)
                # A snapshot migration (or resumption) is one verification
                # transaction. Existing same-snapshot per-selector maintenance
                # keeps its independent pending-row contract.
                if "changed_request_contracts" in report[vendor] or plans[vendor].saved:
                    failed_rows = set(result["failed"]) - set(report[vendor]["cooldown"])
                    if environmental or any(probe_failure.environment_reason(
                        json.loads((root / "evidence" / (build_overlay.PROVEN[cid][2] + ".json")).read_bytes())
                        .get("verdict_reason")) for cid in failed_rows):
                        interrupted.append(vendor)
                fresh_passes = plans[vendor].fresh.intersection(result["passed"])
                resign_plan.remember_version(root, vendor, fresh_passes, report[vendor]["cli"],
                                            plans[vendor].cli_digest, plans[vendor].version,
                                            plans[vendor].checkpoint.identity)
            except (OSError, ValueError, KeyError, TypeError) as error:
                log(f"omnilane: selector evidence did not validate ({error}); live overlay untouched")
                return EXIT_ROLLED_BACK
            lost = sorted(cid for cid, reason in conclusive.items()
                          if not args.allow_shrink or reason == "evidence-tier-regression")
            if lost:
                result["regressed"] = lost
                result["regression_reasons"] = {cid: conclusive[cid] for cid in lost}
                unfinished.append(vendor)
                log(f"omnilane: {vendor}: {len(lost)} selector(s) the live overlay verifies failed "
                    f"this time ({', '.join(cid + ': ' + conclusive[cid] for cid in lost)}); keeping the old pin. Retry later, or pass "
                    "--allow-shrink if they are really gone")
        if interrupted:
            save_passes(plans, sweeps, root, live, original, report, log)
            summary.update(held=interrupted, re_signed=[], installed=False)
            log("omnilane: environmental interruption; live overlay untouched. Retry resign after recovery")
            return EXIT_OPERATOR
        if unfinished:
            regressed = {v: sweeps[v] for v in unfinished if sweeps[v].get("regressed")
                         and ("changed_request_contracts" in report[v] or plans[v].saved)}
            save_passes(plans, regressed, root, live, original, report, log, preserve=True)
            held += unfinished
            hold_reasons.update({vendor: "regressed" if sweeps[vendor].get("regressed")
                                 else "sweep unfinished" for vendor in unfinished})
            proceed = [vendor for vendor in proceed if vendor not in unfinished]
            # An unfinished vendor keeps its old evidence so the rebuild stays honest about it.
            for vendor in unfinished:
                failed_now = set(sweeps[vendor].get("failed", []))
                for entry in probe_sweep.plan(vendor):
                    kept = []
                    if entry["config_id"] in failed_now:
                        kept = keep_failed_output(source / "evidence", root / "evidence", entry["name"])
                        if kept:
                            log(f"omnilane: {vendor}: kept this run's output for {entry['config_id']} "
                                f"as {', '.join(path.name for path in kept)}")
                    for old in (source / "evidence").glob(entry["name"] + ".*"):
                        if entry["config_id"] in invalidated:
                            continue
                        # An older run's .failed.* would overwrite or sit beside this run's.
                        if kept and old.name.startswith(entry["name"] + ".failed."):
                            continue
                        shutil.copy2(old, root / "evidence" / old.name)
    if proceed:
        try:
            for vendor in proceed:
                probe_failure.validate_retry_results(root, vendor, report[vendor]["retry_failed"] + report[vendor]["expired"],
                                                     sweeps[vendor])
        except (OSError, ValueError, KeyError, TypeError) as error:
            log(f"omnilane: retry evidence did not validate ({error}); live overlay untouched")
            return EXIT_ROLLED_BACK
        with contextlib.redirect_stdout(sys.stderr):  # stdout is reserved for --json
            build_overlay.main(["--root", str(root), "--source",
                                f"{overlay.get('host')} / omnilane resign {sweep_id} / "
                                f"re-probed: {', '.join(proceed)}"])
        staged_path = root / "transport-contracts.local.json"
        staged = json.loads(staged_path.read_text())
        fresh_ids = {cid for v in proceed for cid in sweeps[v]["passed"]}
        old_expiries = {m["config_id"]: m["expires_at"] for m in overlay.get("mappings", [])
                        if m.get("expires_at") and m["config_id"] not in fresh_ids}
        for mapping in staged["mappings"]:
            if mapping["config_id"] in old_expiries:
                mapping["expires_at"] = old_expiries[mapping["config_id"]]
        # Only a re-probed vendor gets a new pin; every other drifted one keeps the
        # pin it had, because its new executable was never probed.
        pins_kept = [vendor for vendor in VENDORS if report[vendor]["drifted"] and vendor not in proceed]
        for index, entry in enumerate(staged["evidence"]):
            if entry.get("codesign") is not None:
                # build_overlay anchors every vendor afresh, so a trust recorded on an
                # untouched vendor would vanish with a re-sign of another one.
                old = next((e for e in overlay["evidence"] if e.get("vendor") == entry["vendor"]
                            and e.get("operator_trust")), None)
                try:
                    channels = origin_policy.channels_for(entry["vendor"], recorded_signer(old),
                                                           old["path"] if old else None)
                except (origin_policy.OriginError, OSError):
                    channels = []
                    log(f"omnilane: {entry['vendor']}: origin policy unavailable; "
                        "operator trust was not retained / 無法採用通道檔，未沿用操作者信任")
                if old is not None and adhoc_approved(entry["path"], channels):
                    entry["operator_trust"] = old["operator_trust"]
                    entry["operator_trust_recorded_at"] = old.get("operator_trust_recorded_at")
        pending = retain_held(staged, overlay, pins_kept, hold_reasons, summary["checked_at"],
                              invalidated=stale_proofs)
        unattempted = {cid for v in proceed for cid in selector_recheck.pending_rows(overlay, v)
                       if cid not in set(sweeps[v]["passed"]) | set(sweeps[v]["failed"])}
        selector_recheck.retain_pending(staged, overlay, proceed, summary["checked_at"],
                                        allow_shrink=args.allow_shrink,
                                        expired={cid for v in proceed for cid in report[v]["expired"]} | invalidated,
                                        deferred=unattempted | {cid for v in proceed for cid in report[v]["cooldown"]})
        attempted = {cid for vendor, result in sweeps.items() for cid in result["passed"] + result["failed"]
                     if cid not in report[vendor]["cooldown"]}
        lost_failures = {cid for entry in report.values()
                         for cid, failure in entry["failed_environment"].items()
                         if failure.get("evidence_invalidated") and cid not in attempted}
        staged["unproven"] = [u for u in staged.get("unproven", []) if u["config_id"] not in lost_failures]
        staged["unproven"] += [dict(config_id=cid, verdict_reason=FAILED_INVALIDATED_REASON,
                                    observed_model=None, probed_at=None) for cid in sorted(lost_failures)]
        tool_carry.retain(staged, overlay, {v: sweeps[v]["passed"] for v in proceed})
        staged_path.write_text(json.dumps(staged, indent=2, ensure_ascii=False) + "\n")
        try:
            try:
                before = verified(live)
            except aa_policy.PolicyError:
                before = {vendor: 0 for vendor in VENDORS}
            after = verified(staged_path)
            remaining = {vendor: probe_failure.failed_probes(staged, vendor) for vendor in wanted}
        except (aa_policy.PolicyError, OSError, ValueError, KeyError, TypeError) as error:
            log(f"omnilane: the staged overlay does not load ({error}); live overlay untouched")
            return EXIT_ROLLED_BACK
        summary["verified"] = {"before": before, "after": after}
        empty = [vendor for vendor in proceed if after[vendor] == 0
                 and not selector_recheck.pending_rows(staged, vendor) and
                 not (report[vendor]["only_missing"] and before[vendor] == 0 and
                      not sweeps[vendor]["passed"])]
        if empty:
            log(f"omnilane: staged overlay verifies nothing for {', '.join(empty)}; "
                "live overlay untouched")
            return EXIT_ROLLED_BACK
        for vendor in proceed:
            retained_count = len(selector_recheck.pending_rows(staged, vendor))
            if after[vendor] < max(before[vendor] - retained_count, len(sweeps[vendor]["passed"])):
                log(f"omnilane: {vendor}: fewer selectors verified than expected "
                    f"({before[vendor]} -> {after[vendor]}); see {root}/evidence")
        backup = live.with_name(live.name + f".before-{sweep_id}")
        try:
            for vendor in proceed:
                if (report[vendor]["cli_changed"] and vendor in (args.approve or [])
                        and report[vendor].get("origin_reason") != "origin-approved"):
                    origin_policy.preserve_before_override(vendor, report[vendor]["recorded_codesign"],
                                                           report[vendor]["recorded_cli_path"])
        except (origin_policy.OriginError, OSError) as error:
            log(f"omnilane: cannot preserve prior source channels ({error}); live overlay untouched")
            return EXIT_ROLLED_BACK
        shutil.copy2(live, backup)
        protected = [v for v in proceed if "changed_request_contracts" in report[v] or plans[v].saved]
        expected = {v: set(plans[v].carry) | plans[v].eligible.intersection(sweeps[v]["passed"])
                    for v in protected}
        required = set().union(*expected.values())
        exact = {v: ids for v, ids in expected.items() if report[v]["snapshot_only"]}
        staged_bytes = staged_path.read_bytes()

        def confirm_staged():
            if backup.read_bytes() != original or live.read_bytes() != original or staged_path.read_bytes() != staged_bytes:
                raise ValueError("overlay changed before publication")
            for v in protected:
                if plans[v].checkpoint.identity:
                    confirm_plan(v, plans[v], live, original, report[v])
            if protected:
                # Reload the proofs, including their expiry, after a long sweep/smoke.
                if verified(staged_path, required=required, exact=exact) != after:
                    raise ValueError("staged evidence changed before publication")
        try:
            confirm_staged()
        except (OSError, ValueError, KeyError, TypeError) as error:
            log(f"omnilane: {error}; live overlay untouched")
            return EXIT_ROLLED_BACK
        failures = []
        try:
            if not args.no_smoke:
                for vendor in proceed:
                    if after[vendor] == 0 or report[vendor]["only_missing"] and not sweeps[vendor]["passed"]:
                        continue
                    # Retry proofs stay staged until smoke completes, including
                    # when SIGTERM/SIGKILL prevents Python cleanup from running.
                    ok, detail = smoke(vendor, staged, staged_path)
                    summary.setdefault("smoke", {})[vendor] = {"ok": ok, "detail": detail}
                    log(f"omnilane: {vendor}: smoke {'passed' if ok else 'FAILED'} - {detail}")
                    if not ok:
                        failures.append(vendor)
        except BaseException:
            save_passes(plans, {v: sweeps[v] for v in proceed}, root, live, original, report, log)
            log("omnilane: smoke interrupted; previous overlay preserved")
            raise
        if failures:
            save_passes(plans, {v: sweeps[v] for v in proceed}, root, live, original, report, log)
            log(f"omnilane: smoke failed for {', '.join(failures)}; previous overlay preserved (backup {backup})")
            outcome = EXIT_ROLLED_BACK
        else:
            try:
                confirm_staged()
            except (OSError, ValueError, KeyError, TypeError) as error:
                log(f"omnilane: {error}; live overlay untouched")
                return EXIT_ROLLED_BACK
            aa_policy.atomic_bytes(live, staged_bytes)
            installed = True
            log(f"omnilane: installed {staged_path} over {live} (backup {backup})")
            summary["still_failed_environment"] = {v: rows for v, rows in remaining.items() if rows}
            deterministic = {v: rows for v in wanted if (rows := selector_recheck.deterministic_rows(staged, v))}
            if deterministic:
                summary["deterministic_failures"] = deterministic
            else:
                summary.pop("deterministic_failures", None)
            for vendor, rows in summary["still_failed_environment"].items():
                log(f"omnilane: {vendor}: {len(rows)} configuration(s) remain unverified after "
                    "an environment failure; "
                    f"run `omnilane resign --retry-failed --vendor {vendor}` after fixing the cause")
            summary["failed_retries"] = {
                v: sorted(set(report[v]["retry_failed"]) & set(sweeps[v]["failed"])) for v in proceed
                if set(report[v]["retry_failed"]) & set(sweeps[v]["failed"])}
            selector_pending = selector_recheck.partial_summary(staged, after, proceed)
            partial = {v: state for v, state in selector_pending.items() if state["verified_count"]}
            if selector_pending:
                summary["selector_pending"] = selector_pending
            if partial:
                summary["partially_re_signed"] = partial
            for vendor, state in selector_pending.items():
                disposition = "partially re-signed" if state["verified_count"] else "not re-signed"
                log(f"omnilane: {vendor}: {disposition}, {state['verified_count']} verified, "
                    f"{state['pending_count']} selector(s) pending re-check: " + ", ".join(state["config_ids"]))
            unretained_failures = any(selector_recheck.has_unretained(rows, selector_recheck.pending_rows(staged, vendor))
                                     for vendor, rows in summary["still_failed_environment"].items())
            # Ordinary failed-row retries keep their existing exit-20 contract.
            # Only retained pending rows may settle as deterministic findings
            # without holding the siblings that recovered in this run.
            unretained_failures = unretained_failures or any(
                selector_recheck.has_unretained(rows, selector_recheck.pending_rows(overlay, vendor))
                for vendor, rows in summary["failed_retries"].items())
            if unretained_failures or set(selector_pending) - set(partial):
                outcome = EXIT_OPERATOR
            elif partial:
                outcome = EXIT_PARTIAL
            gaps = {vendor: unprobed(staged, vendor) for vendor in VENDORS}
            gaps = {vendor: rows for vendor, rows in gaps.items() if rows}
            summary["still_unprobed"] = gaps
            if getattr(args, "daily", False) and gaps and outcome in (EXIT_OK, EXIT_PARTIAL):
                outcome = EXIT_OPERATOR
            for vendor, rows in gaps.items():
                # Dispatch refuses these rows until a probe answers them; the next
                # resign picks them up as drift, from a session that can probe them.
                log(f"omnilane: WARNING {vendor}: {len(rows)} configuration(s) are installed "
                    f"unprobed and will be refused: {', '.join(rows)}. Run omnilane resign "
                    f"--vendor {vendor} from a session that can reach its login"
                    + (" (this run also skipped the smoke dispatch)" if args.no_smoke else ""))
    if transition and held and not proceed and outcome == EXIT_OK:
        # Pending metadata on an old snapshot cannot describe the new request
        # contracts. Keep the live overlay byte-for-byte until a sweep succeeds.
        outcome = EXIT_OPERATOR
    if held and not proceed and outcome == EXIT_OK:
        outcome, pending = install_pending(live, overlay, hold_reasons, root,
                                           summary["checked_at"], log, invalidated=stale_proofs)
        installed = outcome == EXIT_OK
    if deferred and outcome in (EXIT_OK, EXIT_PARTIAL):
        current = json.loads(live.read_text())
        counts = verified(live)
        retained = selector_recheck.partial_summary(current, counts, wanted)
        if retained:
            summary["selector_pending"] = retained
            summary["partially_re_signed"] = {v: state for v, state in retained.items() if state["verified_count"]}
        unresolved = any(selector_recheck.has_unretained(rows, selector_recheck.pending_rows(current, v)) or not counts[v]
                         or report[v].get("mapping_pending") for v, rows in deferred.items())
        outcome = EXIT_OPERATOR if unresolved else EXIT_PARTIAL
    summary["deferred_retries"] = deferred
    if held and outcome in (EXIT_OK, EXIT_PARTIAL):
        outcome = EXIT_OPERATOR
    for vendor in held:
        mark = pending.get(vendor, {})
        if not installed:
            log(f"omnilane: {vendor} was not re-signed; live mappings unchanged "
                "(pending update was not installed)")
            continue
        if mark.get("removed"):
            log(f"omnilane: {vendor} mappings removed after two consecutive runs: CLI not found")
            continue
        if not mark:
            log(f"omnilane: {vendor} was not re-signed; no verified mappings to retain "
                f"({hold_reasons[vendor]}).")
            continue
        log(f"omnilane: {vendor} was not re-signed; mappings kept and marked pending re-check "
            f"({hold_reasons[vendor]}; consecutive runs {mark.get('consecutive_runs', 0)}).")
        sweep = summary.get("sweeps", {}).get(vendor, {})
        if sweep.get("outcome") == "unprobeable":
            log(f"omnilane: {vendor}: {sweep['detail']}: omnilane resign --vendor {vendor}")
        elif report[vendor].get("gate", {}).get("allowed"):
            log(f"omnilane: {vendor}: Retry later: omnilane resign --vendor {vendor}")
        else:
            if not report[vendor]["cli"]:
                log(NOT_INSTALLED_MESSAGE.format(vendor=vendor))
            else:
                from verification_status import origin_guidance, first_time_vendor
                guidance = origin_guidance(vendor, report[vendor].get("origin_reason"), report[vendor].get("codesign"),
                                           first_time=first_time_vendor(report[vendor]))
                log(guidance["message"] + " / " + guidance["message_zh_tw"])
    summary["pending_recheck"] = pending
    summary.update(re_signed=[v for v in proceed if summary.get("verified", {}).get("after", {}).get(v)]
                   if outcome != EXIT_ROLLED_BACK else [], held=held,
                   exit_code=outcome, installed=installed, sweep_root=str(root) if root.exists() else None)
    return outcome


def vendor_name(value: str) -> str:
    if value == "agy":
        raise argparse.ArgumentTypeError("the agy CLI belongs to vendor gemini; use --vendor gemini")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                     epilog=__doc__.split("Exit codes:")[1].strip())
    origin_commands = parser.add_mutually_exclusive_group()
    origin_commands.add_argument("--trust-origin", choices=VENDORS, metavar="VENDOR")
    origin_commands.add_argument("--trust-location", choices=VENDORS, metavar="VENDOR")
    origin_commands.add_argument("--revoke-origin", nargs=2, metavar=("VENDOR", "KIND"))
    parser.add_argument("--team", help="explicit Developer ID team; never inferred for adhoc samples")
    parser.add_argument("--check", action="store_true", help="report drift and change nothing")
    parser.add_argument("--init", action="store_true", help="human operator: probe and install the first overlay in a terminal")
    parser.add_argument("--retry-failed", action="store_true",
                        help="retry environment failures now, bypassing only the 20-hour cooldown")
    parser.add_argument("--vendor", action="append", type=vendor_name, choices=VENDORS,
                        help="limit to this vendor; may repeat (the agy CLI is vendor gemini)")
    parser.add_argument("--reprobe-selector", metavar="CONFIG_ID",
                        help="re-probe exactly one conclusive failure with unchanged host and signer pins")
    parser.add_argument("--approve", action="append", choices=VENDORS,
                        help="operator approval to re-probe this vendor despite its signer check")
    parser.add_argument("--trust-adhoc", action="append", choices=VENDORS, metavar="VENDOR",
                        help="operator action: this vendor's executable is re-signed adhoc by a local "
                             "step, so an adhoc update in the same install location may be re-probed "
                             "unattended; may repeat")
    parser.add_argument("--record-signers", action="store_true",
                        help="operator action: adopt the signers of the executables already pinned")
    parser.add_argument("--allow-shrink", action="store_true",
                        help="install even when a selector the live overlay verifies failed this time")
    parser.add_argument("--no-smoke", action="store_true",
                        help="skip ordinary single-snapshot smoke (unavailable for migration, resumption or daily use)")
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    parser.add_argument("--full", action="store_true",
                        help="re-probe every configuration of each --vendor even when its tool "
                             "change could be carried (costs that vendor's whole probe plan)")
    parser.add_argument("--daily", action="store_true",
                        help="persist unresolved verification for doctor and preserve failure exit status")
    try:
        args = parser.parse_args(argv)
        if args.reprobe_selector is not None and (len(args.vendor or ()) != 1 or any((
                args.daily, args.init, args.retry_failed, args.approve, args.allow_shrink,
                args.trust_adhoc, args.trust_origin, args.trust_location, args.revoke_origin,
                args.record_signers, args.no_smoke))):
            parser.error("--reprobe-selector requires exactly one --vendor and cannot combine with other actions")
        if args.init and any((args.daily, args.check, args.retry_failed, args.approve, args.trust_adhoc,
                              args.trust_origin, args.trust_location, args.revoke_origin,
                              args.record_signers, args.allow_shrink, args.no_smoke)):
            parser.error("--init cannot be combined with daily, check, retry, approval or smoke-skipping actions")
        if args.full and (not args.vendor or any((args.daily, args.init, args.reprobe_selector is not None,
                                                    args.record_signers, args.trust_adhoc, args.trust_origin,
                                                    args.trust_location, args.revoke_origin))):
            parser.error("--full requires --vendor and cannot combine with daily, init, single-row "
                         "or source actions")
        if args.team is not None and not args.trust_origin:
            parser.error("--team requires --trust-origin")
        if any((args.trust_origin, args.trust_location, args.revoke_origin)) and any((args.check, args.daily, args.trust_adhoc, args.record_signers, args.approve)):
            parser.error("origin commands cannot be combined with other actions")
    except SystemExit as error:
        supplied = argv if argv is not None else sys.argv[1:]
        explicit_row = any(arg.split("=", 1)[0] == "--reprobe-selector" for arg in supplied)
        if error.code and "--daily" in supplied and "--init" not in supplied and not explicit_row:
            from verification_status import run_daily
            return run_daily(lambda: int(error.code))
        raise
    if args.daily:
        from verification_status import run_daily
        def daily_action():
            if args.no_smoke:
                print("omnilane: --daily requires smoke verification; remove --no-smoke", file=sys.stderr)
                return 2
            code = resign(args, log=lambda text: print(text, file=sys.stderr))
            gaps = getattr(args, "status_summary", {}).get("still_unprobed", {})
            if code in (EXIT_OK, EXIT_PARTIAL) and any(gaps.values()):
                return EXIT_OPERATOR
            return code
        return run_daily(daily_action,
                         args.vendor, lambda: getattr(args, "status_summary", {}))
    code = resign(args, log=lambda text: print(text, file=sys.stderr))
    if args.reprobe_selector is not None:
        # A one-row probe cannot refresh the vendor-wide daily inventory.
        return code
    # A person retrying a daily finding must not leave its old quota/login
    # reason behind. Do not create daily state for hosts that do not use it,
    # and keep --check and source-approval actions read-only with respect to it.
    from verification_status import record, status_path
    summary = getattr(args, "status_summary", None)
    if not args.check and summary and code in (EXIT_OK, EXIT_OPERATOR, EXIT_PARTIAL) and status_path().is_file():
        try:
            record(code, args.vendor, summary)
        except (OSError, ValueError, TypeError, KeyError):
            print("omnilane: verification status could not be refreshed; run `omnilane doctor`.", file=sys.stderr)
            return code or EXIT_HOST_CONFIG
    return code


if __name__ == "__main__":
    raise SystemExit(main())
