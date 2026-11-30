"""Recover one source-proven negative row without replacing the evidence of its peers."""
from __future__ import annotations

import contextlib
import copy
import json
import sys
from pathlib import Path

import aa_policy
import build_overlay
import probe_failure
import probe_sweep
import selector_recheck


class Ineligible(ValueError):
    """The requested selector has no current, conclusive negative proof."""


def select(overlay, vendor, cid):
    row = build_overlay.ROWS.get(cid)
    if row is None:
        raise Ineligible("unknown selector ID")
    if row["vendor"] != vendor:
        raise Ineligible(f"selector belongs to {row['vendor']}, not {vendor}")
    if any(m["config_id"] == cid for m in overlay["mappings"]):
        raise Ineligible("selector already has a mapping; use ordinary resign for pending mappings")
    entry = next((x for x in probe_sweep.plan(vendor) if x["config_id"] == cid), None)
    if entry is None or cid not in selector_recheck.deterministic_rows(overlay, vendor):
        raise Ineligible("selector has no current conclusive failure")
    prior = next(u for u in overlay["unproven"] if u["config_id"] == cid)
    if prior.get("pending_recheck"):
        raise Ineligible("selector is pending its ordinary re-check")

    # The operator chooses an ID, never a path, command, or self-declared failure class.
    protected = probe_failure.pinned_failures(overlay) or {}
    files = protected.get(cid, {})
    if not {"stdout", "stderr", "json"} <= files.keys():
        raise Ineligible("selector has no complete anchored negative evidence")
    manifest, = [e for e in overlay["evidence"] if "vendor" not in e
                 and Path(e["path"]).name == "probe-manifest.json"]
    source = Path(manifest["path"]).parent
    for suffix in probe_failure.RAW_SUFFIXES:
        path = source / "evidence" / f"{entry['name']}.{suffix}"
        if path.exists() != (suffix in files) or (suffix in files and str(path) != files[suffix]["path"]):
            raise Ineligible("selector evidence is not bound to its original request")
    command = probe_sweep.command(vendor, entry["model"], entry["effort"])
    descriptor, verdict = probe_failure.judge(source, entry, vendor, command, probe_sweep.TOKENS[vendor], legacy=True)
    if (verdict[0] != "fail" or probe_failure.environment_reason(verdict[1])
            or verdict[1] != prior["verdict_reason"]):
        raise Ineligible("recorded failure differs from the raw conclusive verdict")
    return entry, source, descriptor.get("required_evidence_tier")


def run_probe(vendor, entry, root, minimum, log):
    """Fresh evidence only; the normal answer retry and vendor isolation are shared."""
    name = entry["name"]
    saved = root / "retry-before"
    saved.mkdir()
    for suffix in probe_failure.RAW_SUFFIXES:
        path = root / "evidence" / f"{name}.{suffix}"
        if path.is_file():
            path.rename(saved / path.name)
    command, options = probe_failure.prepare_request(vendor, root, entry)
    probe_failure.probe_with_answer_retry(vendor, name, command, options, set(), log)
    descriptor, verdict = probe_failure.judge(root, entry, vendor, command, probe_sweep.TOKENS[vendor])
    if minimum is not None:
        descriptor["required_evidence_tier"] = minimum
        if minimum not in probe_failure.TIER_RANK:
            raise ValueError("unrecognized prior evidence tier")
        if verdict[0] == "pass" and probe_failure.TIER_RANK[verdict[3]] < probe_failure.TIER_RANK[minimum]:
            verdict = ("fail", "evidence-tier-regression", verdict[2], verdict[3])
    descriptor.update(zip(("verdict", "verdict_reason", "observed_model", "evidence_tier"), verdict))
    (root / "evidence" / f"{name}.json").write_text(json.dumps(descriptor, indent=2) + "\n")
    return verdict


def build_candidate(overlay, source, root, cid):
    """Reuse the official overlay builder; carry unrelated rows and shared pins verbatim."""
    with contextlib.redirect_stdout(sys.stderr):
        try:
            build_overlay.main(["--root", str(root), "--source", f"omnilane single selector reprobe {cid}"])
        except SystemExit as error:
            raise ValueError("candidate builder rejected the new evidence") from error
    path = root / "transport-contracts.local.json"
    built = json.loads(path.read_bytes())
    target, = [m for m in built["mappings"] if m["config_id"] == cid]
    staged = copy.deepcopy(overlay)
    staged["source"] = built["source"]
    staged["mappings"].append(target)
    staged["unproven"] = [u for u in staged["unproven"] if u["config_id"] != cid]
    anchor, = [e for e in staged["evidence"] if "vendor" not in e
               and Path(e["path"]).name == "probe-manifest.json"]
    manifest, digest = aa_policy._read_json(source / "probe-manifest.json")
    if digest != anchor["sha256"]:
        raise ValueError("original manifest changed during probe")
    manifest["probe_runs"][cid] = target["evidence_refs"]
    del manifest["failed_probe_runs"][cid]
    # Environmental failure validation locates sibling raw files relative to
    # this new manifest. Rebind only identical copies to that directory.
    for other_id, refs in manifest["failed_probe_runs"].items():
        name = build_overlay.PROVEN[other_id][2]
        for suffix, ref in refs.items():
            if suffix not in probe_failure.RAW_SUFFIXES:
                raise ValueError("unrecognized negative evidence stream")
            new = root / "evidence" / f"{name}.{suffix}"
            if build_overlay.sha256(new) != ref["sha256"]:
                raise ValueError("a retained negative evidence file changed")
            ref["path"] = str(new)
    manifest_path = root / "probe-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    anchor.update(path=str(manifest_path), sha256=build_overlay.sha256(manifest_path))
    path.write_text(json.dumps(staged, indent=2, ensure_ascii=False) + "\n")
    return path, staged
