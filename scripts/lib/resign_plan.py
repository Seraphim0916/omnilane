"""Use the same row selection and request budget for preview and execution."""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field

import aa_policy
import build_overlay
import cli_provenance
import probe_failure
import probe_sweep
import resign_checkpoint
import selector_recheck
import transport_compat


def version_matches(anchor, version):
    if anchor.get("cli_version"):
        return anchor["cli_version"] == version
    # Older overlays can prove the version through the pinned binary itself,
    # but only in one of the install layouts recognized by source policy.
    path = anchor["path"]
    family = cli_provenance.family(path)
    words = version.split()
    if words[:1] in (["codex-cli"], ["grok"], ["grok-cli"]):
        words = words[1:]
    if family == path or not words:
        return False
    token = words[0].removeprefix("v")
    bundle = cli_provenance.CLAUDE_BUNDLE.search(path)
    if bundle:
        return bundle["version"] == token
    return (cli_provenance.VERSION_SEGMENT.fullmatch(token) is not None
            and path in (family.replace("<version>", token), family.replace("<version>", "v" + token)))


def source_pin(overlay, vendor, cli):
    return next((e for e in overlay["evidence"] if e.get("vendor") == vendor
                 and e["path"] == cli), {})


def annotation_proofs(overlay, source_rows, source, changed, stale_vendors):
    """Locally re-judge an anchored response when only its score explanation changed.

    The ordinary dispatcher continues to validate both frozen registry digests.
    Only maintenance can bind these bytes to a new snapshot, after the host
    pins, signed archive, runner and exact new request have been checked.
    """
    if overlay["schema_version"] != 2:
        return {}
    proven = {}
    for mapping in overlay["mappings"]:
        cid = mapping["config_id"]
        if cid not in changed or mapping.get("pending_recheck"):
            continue
        row = build_overlay.ROWS[cid]
        old = transport_compat.row_contract(source_rows[cid])
        new = transport_compat.row_contract(row)
        if row["vendor"] in stale_vendors or not all(isinstance(r.get("reason"), str) for r in (old, new)):
            continue
        old.pop("reason")
        new.pop("reason")
        selector = transport_compat.selector_contract(row)
        if old != new or source["selectors"].get(cid) != selector or transport_compat.expired(mapping.get("expires_at")):
            continue
        files = mapping["evidence_refs"]  # already authenticated by validate_transport_overlay
        descriptor, digest = aa_policy._read_json(files["json"]["path"])
        if digest != files["json"]["sha256"] or transport_compat.expired(descriptor.get("expires_at")):
            continue
        observed = transport_compat.checked_descriptor(row, selector, files, descriptor)
        if (observed.get("verdict") == "pass" and observed.get("evidence_tier") == mapping.get("evidence_tier", "selector-only")
                and observed.get("probed_at") == mapping["verified_at"]):
            proven[cid] = files
    return proven


def remember_version(root, vendor, passed, cli, digest, version, binding):
    """Bind a version observation only to evidence freshly obtained in this run."""
    for e in probe_sweep.plan(vendor):
        if e["config_id"] not in passed:
            continue
        path = root / "evidence" / (e["name"] + ".json")
        record = json.loads(path.read_bytes())
        record["resign_cli"] = dict(path=cli, sha256=digest, version=version,
                                    binding=binding, config_id=e["config_id"])
        path.write_text(json.dumps(record, indent=2) + "\n")


def cooldowns(entry, pending, interactive, immediate):
    retry, cooling = [], {}
    for cid, failure in entry["failed_environment"].items():
        blocked, until = (probe_failure.pending_cooldown(pending[cid])
                          if cid in pending and not failure.get("evidence_invalidated")
                          else probe_failure.cooldown(failure["last_failed_at"]))
        if blocked and not (interactive if cid in pending else immediate):
            cooling[cid] = until
        else:
            retry.append(cid)
    entry.update(retry_failed=retry, cooldown=cooling)
    return cooling


def request_budget(vendor, probes, smoke, *, single=False):
    preflight = int(bool(probes) and not single and vendor in probe_sweep.KEYCHAIN_VENDORS
                    and sys.platform == "darwin" and os.environ.get("OMNILANE_PROBE_ANY_SESSION") != "1"
                    and probe_sweep.session_manager() not in ("", "Aqua"))
    planned = probes + preflight + int(smoke)
    # The sweep may retry a transient error once. Claude may also retry a
    # missing answer token once per selector, shared across sweep attempts.
    extra = (int(not single) + int(vendor == "claude")) * probes
    return dict(planned_probe_requests=probes, planned_preflight_requests=preflight,
                planned_smoke_requests=int(smoke), planned_real_requests=planned, max_real_requests=planned + extra)


def budget_line(vendor, entry):
    return (f"omnilane: {vendor}: {entry['planned_real_requests']} real request(s) planned "
            f"({entry['planned_probe_requests']} selector probes, {entry['planned_preflight_requests']} session preflight, "
            f"{entry['planned_smoke_requests']} smoke on success, up to "
            f"{entry['max_real_requests']} requests including retries) / "
            f"將對 {vendor} 發 {entry['planned_real_requests']} 個真實請求"
            f"（含重試最多 {entry['max_real_requests']} 個）")


def total_budget_line(entries):
    """One line before the first probe: the whole run's request budget."""
    if not entries:
        return None
    planned = sum(entry["planned_real_requests"] for entry in entries.values())
    ceiling = sum(entry["max_real_requests"] for entry in entries.values())
    names = ", ".join(entries)
    return (f"omnilane: this run will send {planned} real request(s) in total to {names} "
            f"(up to {ceiling} including retries); each vendor's line follows / "
            f"這次共將對 {'、'.join(entries)} 發 {planned} 個真實請求（含重試最多 {ceiling} 個），"
            "各家明細如下")


@dataclass
class Plan:
    eligible: set
    carry: dict
    checkpoint: resign_checkpoint.Checkpoint
    saved: dict
    version: str
    cli_digest: str
    observed: set = field(default_factory=set)

    @property
    def fresh(self):
        return self.eligible.difference(self.saved)

    def stage(self, root, vendor):
        for entry in probe_sweep.plan(vendor):
            cid, name = entry["config_id"], entry["name"]
            if cid in self.carry:
                resign_checkpoint.place(self.carry[cid], root / "evidence", name)
            elif cid in self.saved:
                resign_checkpoint.place(self.checkpoint.files(self.saved[cid], entry), root / "evidence", name)

    def run(self, root, vendor, entry, invalidated, immediate, log):
        self.stage(root, vendor)
        retry = self.fresh.intersection(entry["retry_failed"])
        expired = self.fresh.intersection(entry["expired"])
        refresh = retry & invalidated
        # A planned row can have a descriptor even when its mapping is refused.
        # Move staged stale streams aside so optional records cannot leak across runs.
        reset = self.fresh - retry - expired
        for e in probe_sweep.plan(vendor):
            if e["config_id"] not in reset:
                continue
            for suffix in probe_failure.RAW_SUFFIXES:
                old = root / "evidence" / (e["name"] + "." + suffix)
                if old.exists():
                    before = root / "retry-before"
                    before.mkdir(exist_ok=True)
                    old.replace(before / old.name)
        result = probe_failure.run_sweep(vendor, root, log=log,
            only_missing=bool(entry["only_missing"] or self.carry or self.saved),
            retry_failed=sorted(retry - invalidated), refresh_invalidated=sorted(refresh),
            refresh_expired=sorted(expired), skip_configs=entry["cooldown"], retry_now=immediate,
            per_selector=not entry["only_missing"] or bool(entry.get("pending_selectors")),
            selected=self.fresh, on_pass=self.observed.add)
        if self.saved:
            if set(self.saved).intersection(result["passed"]) or set(self.saved).intersection(result["failed"]):
                raise ValueError("sweep attempted a restored selector")
            result["passed"] = sorted(self.saved) + list(result["passed"])
        if self.carry or self.saved:
            seen = set(result["passed"]) | set(result["failed"])
            if not seen <= self.eligible:
                raise ValueError("sweep disagrees with the authorized selector plan")
            if result["outcome"] == "done" and seen != self.eligible:
                result.update(outcome="unprobeable", detail="the sweep did not complete every planned selector")
        return result


def plan(vendor, entry, overlay, anchors, live, digest, home, version, carry, no_smoke):
    ids = {e["config_id"] for e in probe_sweep.plan(vendor)}
    cli = anchors["cli"]
    pin = source_pin(overlay, vendor, str(cli))
    # An unchanged pin is sufficient for planning ordinary fresh probes. Its
    # actual signer is checked again before any checkpoint can be saved.
    facts = entry.get("codesign") or pin.get("codesign") or {}
    identity = resign_checkpoint.binding(vendor, live, digest, anchors, facts, version,
                                         entry["recorded_codesign"], entry["recorded_cli_path"])
    narrow = (entry["snapshot_only"] and identity and pin and version_matches(pin, version)
              and pin.get("codesign") == facts)
    if entry["snapshot_only"] and not narrow:
        entry["only_missing"] = False
    carry = {cid: files for cid, files in carry.items() if cid in ids} if narrow else {}
    if entry["only_missing"] or narrow:
        ids &= (set(entry["unprobed"]) | set(entry["retry_failed"]) | set(entry["expired"])
                | (set(entry["changed_request_contracts"]) if narrow else set()))
    eligible = ids.difference(carry, entry["cooldown"])
    checkpoint = resign_checkpoint.Checkpoint(home, vendor, identity)
    minimum = {cid: m.get("evidence_tier", "selector-only")
               for cid, m in selector_recheck.retained_mappings(overlay, vendor).items()}
    saved = checkpoint.validated(eligible, minimum)
    result = Plan(eligible, carry, checkpoint, saved, version, build_overlay.sha256(cli))
    smoke = not no_smoke and bool(eligible or not entry["only_missing"])
    rejudged = set(carry).intersection(entry.get("metadata_only_config_ids", []))
    entry.update(snapshot_only=bool(narrow), probe_config_ids=sorted(result.fresh),
                 carried_config_ids=sorted(set(carry) - rejudged), locally_reverified_config_ids=sorted(rejudged),
                 resumed_config_ids=sorted(saved), **request_budget(vendor, len(result.fresh), smoke))
    return result
