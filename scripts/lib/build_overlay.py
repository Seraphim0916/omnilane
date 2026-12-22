#!/usr/bin/env python3
"""Build the merged omnilane AA transport overlay from verified probe evidence.

PROVEN enumerates known (config_id, selector) probe candidates. Only passing
host evidence creates a mapping; each mapped entry corresponds to a run whose raw
stdout/stderr is hashed into the manifest, so the overlay's evidence[] anchors
the whole set.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
import hashlib
import json
import os
import shutil
import subprocess
import socket
from collections import Counter
from datetime import datetime, timezone
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cli_provenance  # noqa: E402
import transport_compat  # noqa: E402

REPO = Path(os.environ.get("OMNILANE_REPO") or Path(__file__).resolve().parents[2])
HOME = Path.home()
SWEEP_ID = os.environ.get("OMNILANE_TRANSPORT_SWEEP_ID", "overlay-reprobe-20260909")
DEFAULT_ROOT = HOME / ".omnilane" / "transport-evidence" / SWEEP_ID
REGISTRY = json.loads((REPO / "config/aa-model-policy.json").read_text())
ROWS = {r["id"]: r for r in REGISTRY["scored_configs"]}
IDENTITY_FIELDS = ("vendor", "model", "effort", "reasoning", "fallback")

# config_id -> (selector_type, runtime_model, probe evidence basename)
PROVEN: dict[str, tuple[str, str, str]] = {}

# AA v5.0.1 (2026-11-10) scores only the max row of gpt-6-sol, gpt-5.6-luna and
# gpt-5.6-terra, and no row of gpt-5.6-sol; unscored rows have nothing to prove.
ALL_EFFORTS = ["max", "xhigh", "high", "medium", "low"]
for model, efforts in [("gpt-6.3-astra", ALL_EFFORTS),
                       ("gpt-6.2-astra", ALL_EFFORTS), ("gpt-6.2-sol", ALL_EFFORTS),
                       ("gpt-6-astra", ALL_EFFORTS), ("gpt-6.1-sol", ALL_EFFORTS), ("gpt-6-sol", ["max"]),
                       ("gpt-6-luna", ALL_EFFORTS),
                       ("gpt-5.6-luna", ["max"]),
                       ("gpt-5.6-terra", ["max"]), ("gpt-6.1-terra", ALL_EFFORTS)]:
    for effort in efforts:
        cid = f"codex/{model.replace('.', '-')}" + ("" if effort == "max" else f"-{effort}")
        ev = f"cx-avail-{model.replace('.', '_')}" if effort == "high" else f"cx-{model.replace('.', '_')}-{effort}"
        PROVEN[cid] = ("model_and_effort", model, ev)

# AA scores grok-4.7 at xhigh and high only; its base row is the xhigh one.
PROVEN["grok/grok-4-7"] = ("cli_reasoning_effort", "grok-4.7", "gk-grok-4_7-xhigh")
PROVEN["grok/grok-4-7-high"] = ("cli_reasoning_effort", "grok-4.7", "gk-grok-4_7-high")
PROVEN["grok/grok-4-7-low"] = ("cli_reasoning_effort", "grok-4.7", "gk-grok-4_7-low")
# Known selectors are probe candidates, not host authorization. Ultra access and
# successful evidence are still required, including explicit-only proxy bounds.

for cid, rid, ev in [
    ("gemini/gemini-4-argon", "gemini-4-argon-high", "agy-gemini-4-argon-high"),
    ("gemini/gemini-4-argon-medium", "gemini-4-argon-medium", "agy-gemini-4-argon-medium"),
    ("gemini/gemini-3-8-flash", "gemini-3.8-flash-high", "agy-gemini-3_8-flash-high"),
    ("gemini/gemini-3-8-flash-medium", "gemini-3.8-flash-medium", "agy-gemini-3_8-flash-medium"),
    ("gemini/gemini-3-8-flash-low", "gemini-3.8-flash-low", "agy-gemini-3_8-flash-low"),
    *[(f"gemini/{model}-{effort}", f"{model}-{effort}", f"agy-{model}-{effort}")
      for model in ("claude-opus-5-5", "claude-sonnet-5-5") for effort in ("high", "medium", "low")],
    # agy 1.5.5 lists Carbon only for Ultra / ADC sign-ins; a host without that access fails the probe.
    *[("gemini/gemini-4-carbon" + ("" if effort == "high" else f"-{effort}"), f"gemini-4-carbon-{effort}",
       f"agy-gemini-4-carbon-{effort}") for effort in ("high", "medium", "low")],
    # AA's unsuffixed Helium row is XHigh. Hydrogen and Neon XHigh remain unverified.
    ("gemini/gemini-helium", "gemini-helium-xhigh", "agy-gemini-helium-xhigh"),
    *[(f"gemini/{model}-{effort}", f"{model}-{effort}", f"agy-{model}-{effort}")
      for model in ("gemini-4-hydrogen", "gemini-4-neon", "gemini-helium") for effort in ("high", "medium", "low")],
]:
    PROVEN[cid] = ("model_id_encoded_effort", rid, ev)

# Explicit-only proxy selectors still require a successful host probe.
PROVEN["gemini/gemini-pro-orchestrator-g1-pro"] = (
    "model_and_effort", "gemini-pro-orchestrator-g1-pro", "agy-gemini-pro-orchestrator-g1-pro")
for cid, row in ROWS.items():
    if row.get("score_source") != "upper-bound":
        continue
    vendor, model, effort = row["vendor"], row["model"], row["effort"]
    selector = "model_id_encoded_effort" if vendor == "gemini" else (
        "cli_reasoning_effort" if vendor == "grok" else "model_and_effort")
    runtime = f"{model}-{effort}" if vendor == "gemini" else model
    PROVEN[cid] = (selector, runtime, (f"agy-{runtime}" if vendor == "gemini"
                                     else f"bound-{vendor}-{model}-{effort}"))

# AA v5.0.1 scores claude-opus-5 at max only.
for model, efforts in [("claude-opus-5-6", ALL_EFFORTS), ("claude-sonnet-5-6", ALL_EFFORTS),
                       ("claude-opus-5", ["max"]), ("claude-opus-5-5", ALL_EFFORTS),
                       ("claude-sonnet-5-5", ALL_EFFORTS), ("claude-haiku-5-5", ALL_EFFORTS)]:
    for effort in efforts:
        cid = f"claude/{model}" + ("" if effort == "max" else f"-{effort}")
        PROVEN[cid] = ("model_and_effort", model, f"cl-{model}-{effort}")
# gpt-6-astra rejects effort "none" upstream ("Unsupported value: 'none' is not
# supported with the 'gpt-6-astra' model"), so it has no non-reasoning selector.
# Of the non-reasoning rows, AA v5.0.1 scores only gpt-6.1-terra's here.
for model in ["gpt-6.1-terra"]:
    PROVEN[f"codex/{model.replace('.', '-')}-non-reasoning"] = (
        "model_and_effort", model, f"cx-{model.replace('.', '_')}-none")

# Default (no --effort) Haiku 4.5 spent 124 thinking tokens, so the selector
# lands on the reasoning row rather than its non-reasoning sibling.
PROVEN["claude/claude-4-5-haiku-reasoning"] = (
    "model_and_effort", "claude-haiku-4-5", "cl-rmode-claude-haiku-4-5-noeffort")

# AA v5.0.1 no longer scores claude-sonnet-5, claude-opus-4-8/4-7/4-6 or
# claude-sonnet-4-6, so they left PROVEN with the 2026-11-10 snapshot.

# Fable is listed so its failures reach unproven[] rather than vanishing. Its
# probes were refused for quota on 2026-09-07 and again on 2026-09-09; the
# verdict decides whether these rows become mappings or stay visible failures.
for model in ("claude-fable-5-1", "claude-fable-5-2", "claude-mythos-5-2"):
    for effort in ALL_EFFORTS:
        cid = f"claude/{model}" + ("" if effort == "max" else f"-{effort}")
        PROVEN[cid] = ("model_and_effort", model, f"cl-{model}-{effort}")

# A withdrawn or comparison-only row is never a candidate for a host proof.
PROVEN = {cid: mapping for cid, mapping in PROVEN.items() if cid in ROWS}

# The same per-host overrides scripts/lib/common.sh vendor_bin() gives the runners.
@lru_cache(maxsize=None)
def _shell_vendor_bin(name: str, environment: tuple[tuple[str, str], ...]) -> str:
    """Cache the shell's rule for this process environment, including local.sh."""
    vendor = "gemini" if name == "agy" else name
    result = subprocess.run(
        ["bash", "-uc", 'source "$1" >&2 || exit; vendor_bin "$2"',
         "omnilane-vendor-bin", str(Path(__file__).with_name("common.sh")), vendor],
        env=dict(environment), stdin=subprocess.DEVNULL,
        capture_output=True, text=True, check=True,
    )
    return result.stdout.rstrip("\n")


def cli_command(name: str) -> str:
    """The command dispatch runs for this CLI: its *_BIN override, else the bare name."""
    return _shell_vendor_bin(name, tuple(sorted(os.environ.items()))) or name


def cli_path(name: str) -> Path:
    """Anchor the executable the runners resolve, not a version pinned here.

    The runners invoke the *_BIN override when a host sets one and the bare name
    otherwise, so the overlay must hash that same binary: a second install on PATH
    is not the one that answers a dispatch. aa_policy opens evidence with
    O_NOFOLLOW, so this resolves past the symlink.
    """
    found = shutil.which(cli_command(name))
    if not found:
        raise SystemExit(f"cannot resolve the {name} CLI to anchor its evidence")
    return Path(found).resolve()


RUNNERS = {"grok": "run-grok.sh", "codex": "run-codex.sh", "claude": "run-claude.sh",
           "gemini": "run-gemini.sh"}
CLI_NAMES = {"grok": "grok", "codex": "codex", "claude": "claude", "gemini": "agy"}


def core_evidence() -> list[tuple[Path, str]]:
    """Resolved when a build runs, not at import: a host missing one CLI can
    still load this module to read PROVEN."""
    anchors = []
    for vendor in ("grok", "codex", "claude", "gemini"):
        if shutil.which(cli_command(CLI_NAMES[vendor])) is None:
            continue  # not installed here: main() signs nothing for it
        anchors += [(cli_path(CLI_NAMES[vendor]), vendor),
                    (REPO / "scripts/runners" / RUNNERS[vendor], vendor)]
    return anchors


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def unscored_proven(probe_runs, rows=None) -> list[str]:
    """Probed rows the registry does not score, e.g. one the benchmark withdrew.

    Their old evidence maps to nothing, so they are left out of the overlay
    instead of aborting the build on a missing registry row.
    """
    rows = ROWS if rows is None else rows
    return sorted(cid for cid in PROVEN if cid in probe_runs and cid not in rows)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=DEFAULT_ROOT,
        help=f"probe sweep root (default: {DEFAULT_ROOT})",
    )
    parser.add_argument(
        "--source",
        default=os.environ.get("OMNILANE_TRANSPORT_SOURCE")
        or f"{socket.gethostname()} / build_overlay {datetime.now(timezone.utc).date().isoformat()}",
        help="free-text provenance recorded in the overlay",
    )
    args = parser.parse_args(argv)
    root = args.root.expanduser()

    manifest = {"probe_runs": {}, "failed_probe_runs": {}, "failure_metadata_version": 1}
    unproven = []
    # Evidence written before 0.42.6 carries no tier; it proved the selector and
    # nothing about who answered, which is exactly what selector-only records.
    tiers: dict[str, str] = {}
    versions = {}
    for cid, (_, _, ev) in sorted(PROVEN.items()):
        entry = {}
        for suffix in ("json", "stdout", "stderr", "rollout", "cli_log"):
            path = root / "evidence" / f"{ev}.{suffix}"
            if path.exists():
                entry[suffix] = {"path": str(path), "sha256": sha256(path)}
        if "json" not in entry:
            # A vendor nobody is logged in to was never probed; that is a gap in this
            # host's overlay, not a reason to refuse to sign the vendors that were.
            unproven.append({"config_id": cid, "verdict_reason": "not probed on this host",
                             "observed_model": None, "probed_at": None})
            continue
        descriptor_path = Path(entry["json"]["path"])
        descriptor = json.loads(descriptor_path.read_text())
        if not isinstance(descriptor, dict):
            raise SystemExit(f"invalid probe descriptor for {cid}: {ev}")
        row = ROWS.get(cid)
        descriptor = transport_compat.checked_descriptor(
            row, transport_compat.selector_contract(row) if row else None, entry, descriptor)
        if descriptor.get("verdict") != "pass":
            unproven.append({
                "config_id": cid,
                "verdict_reason": descriptor.get("verdict_reason") or f"verdict: {descriptor['verdict']}",
                "observed_model": descriptor.get("observed_model"),
                "probed_at": descriptor.get("probed_at") or datetime.fromtimestamp(
                    descriptor_path.stat().st_mtime, timezone.utc).isoformat(),
                **({"last_failed_at": descriptor["last_failed_at"]}
                   if "last_failed_at" in descriptor else {}),
            })
            # Negative proof is integrity-protected, but never grants authority.
            manifest["failed_probe_runs"][cid] = entry
            continue
        tier = descriptor.get("evidence_tier", "selector-only")
        if tier not in ("billed-model", "client-echo", "selector-only"):
            raise SystemExit(f"unknown evidence tier for {cid}: {tier}")
        tiers[cid] = tier
        observation = descriptor.get("resign_cli")
        if (row and isinstance(observation, dict)
                and all(isinstance(observation.get(k), str) for k in ("path", "sha256", "version"))
                and 0 < len(observation["version"]) <= 80):
            key = (row["vendor"], observation["path"], observation["sha256"])
            versions.setdefault(key, set()).add(observation["version"])
        manifest["probe_runs"][cid] = entry
    manifest_path = root / "probe-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")

    anchors = core_evidence()
    anchored = {vendor for _, vendor in anchors}
    mappings = []
    unscored = unscored_proven(manifest["probe_runs"])
    for cid, (selector, runtime_model, _) in sorted(PROVEN.items()):
        if cid not in manifest["probe_runs"] or cid in unscored:
            continue
        row = ROWS[cid]
        if row["vendor"] not in anchored:
            # Evidence with no executable to pin it to verifies nothing.
            unproven.append({"config_id": cid, "verdict_reason": "vendor CLI is not installed",
                             "observed_model": None, "probed_at": None})
            continue
        mapping = {
            "config_id": cid,
            "identity": {key: row[key] for key in IDENTITY_FIELDS},
            "runtime_model": runtime_model,
            "runtime_effort": row["effort"],
            "selector_type": selector,
            "verification": "request-selector-contract",
            "evidence_tier": tiers.get(cid, "selector-only"),
        }
        if selector == "cli_reasoning_effort":
            mapping["cli_flag"] = "--reasoning-effort"
        descriptor = json.loads(Path(manifest["probe_runs"][cid]["json"]["path"]).read_text())
        mapping.update(transport_compat.provenance(
            row, REGISTRY["snapshot"]["id"], manifest["probe_runs"][cid], descriptor))
        mappings.append(mapping)

    evidence = []
    for path, vendor in anchors:
        anchor = {"path": str(path), "sha256": sha256(path), "vendor": vendor}
        if path.name != RUNNERS[vendor]:
            # The signer an unattended re-sign is later held to; see cli_provenance.
            anchor["codesign"] = cli_provenance.facts(path)
            matching = versions.get((vendor, str(path), anchor["sha256"]), set())
            if len(matching) == 1:
                anchor["cli_version"] = next(iter(matching))
        evidence.append(anchor)
    evidence.append({"path": str(manifest_path), "sha256": sha256(manifest_path)})

    overlay = {
        "schema_version": 2,
        "compatibility_version": transport_compat.VERSION,
        "snapshot_id": REGISTRY["snapshot"]["id"],
        "host": socket.gethostname(),
        "source": args.source,
        "evidence": evidence,
        "mappings": mappings,
        "unproven": unproven,
    }
    out = root / "transport-contracts.local.json"
    out.write_text(json.dumps(overlay, indent=2, ensure_ascii=False) + "\n")
    spread = Counter(m["evidence_tier"] for m in mappings)
    print(f"wrote {out} with {len(mappings)} mappings and {len(evidence)} evidence anchors")
    print("  evidence tiers: " + ", ".join(f"{tier} {count}" for tier, count in sorted(spread.items())))
    if unscored:
        print("  left out, not scored by the registry: " + ", ".join(unscored))


if __name__ == "__main__":
    main()
