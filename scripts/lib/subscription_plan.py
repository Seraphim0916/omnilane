#!/usr/bin/env python3
"""`omnilane subscription plan`: local routing lines for the user's actual subscriptions.

The shipped routing.yaml assumes the top personal tier of every vendor. This computes,
per lane, whether that shipped line still fits the user's tiers and, where it does not,
a replacement line:

* value lanes (`aa_rebaseline.VALUE_LANES`) re-run the repo's own value rule
  (`aa_rebaseline.value_picks`) on the rows the user's tiers can call;
* purpose-ordered lanes keep the shipped order restricted to callable rows;
* pool weighting: a row from a `small` (or unknown) pool may not head a high-volume
  lane, and the head of a purpose-bound lane must be a vendor other than the user's
  largest pool. Rows that may not head stay in the chain behind those that may;
* the remaining callable shipped rows follow as tail rows, so `--vendor` and low caller
  ceilings still resolve.

A vendor whose plan is unknown (not detected, not declared) is planned as the shipped
top tier (`default_assumes`): its rows keep every place the shipped table gives them.
With no known plan at all nothing changes.

`--apply` writes only over a file this tool generated and that nobody edited since
(header marker plus body hash); a hand-written `routing.local.yaml` is never replaced.

Out of scope: reordering on live remaining quota, and failover after a quota error.
Nothing is written without `--apply`, and never automatically.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import hashlib
import shutil
import subprocess
import tempfile
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import subscription_detect as sd  # noqa: E402

_spec = importlib.util.spec_from_file_location("aa_rebaseline", REPO / "scripts" / "aa_rebaseline.py")
aa = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(aa)

HIGH_VOLUME = {"hardest-coding", "bulk-mechanical", "triage", "fast-agentic"}
LOW_VOLUME = {"hard-judgment", "taste-final", "ui-draft", "long-context", "live-search"}
PURPOSE_BOUND = {"consult", "coding-overflow"}
POOL_RANK = {"large": 3, "medium": 2, "small": 1, "unknown": 0}
EFFORT_SUFFIX = re.compile(r"-(low|medium|high|xhigh)$")
MARKER = "# omnilane subscription plan: generated; body-sha256="
MARKER_RE = re.compile(r"^# omnilane subscription plan: generated; body-sha256=([0-9a-f]{64})$")
Row = Tuple[str, str, str]  # vendor, model as written in routing.yaml, effort ("-" when none)


def parse_routing(path: Path) -> Dict[str, Tuple[List[Row], bool, str]]:
    """lane -> (rows, ends with `off`, raw line); lanes whose value starts with off/vote are skipped."""
    table = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^([a-z][a-z-]*):\s*(.+)$", line.split("#")[0].rstrip())
        if not match or match.group(2).split()[0] in ("off", "vote", "exec"):
            continue
        rows, off = [], False
        for segment in match.group(2).split("|"):
            parts = segment.split()
            if parts == ["off"]:
                off = True
            elif len(parts) >= 2:
                rows.append((parts[0], parts[1], parts[2] if len(parts) > 2 else "-"))
        table[match.group(1)] = (rows, off, line)
    return table


def family(vendor: str, model: str) -> str:
    return EFFORT_SUFFIX.sub("", model) if vendor == "gemini" else model


class Profile:
    """The user's effective tiers and what they allow."""

    def __init__(self, eff: Dict[str, dict], tiers: dict):
        self.eff, self.tiers = eff, tiers
        # Unknown plan -> planned as the shipped top tier, never as a degraded pool.
        self.assumed = {v: tiers.get("default_assumes", {}).get(v) for v, info in eff.items()
                        if (info.get("plan") or "unknown") == "unknown"}
        ranked = {v: POOL_RANK.get(info.get("pool_class") or "unknown", 0) for v, info in eff.items()
                  if v not in self.assumed and info.get("plan") != "none"
                  and POOL_RANK.get(info.get("pool_class") or "unknown", 0) > 0}
        top = max(ranked.values(), default=0)
        largest = {v for v, r in ranked.items() if r == top and r > 0}
        # When every known vendor ties for the top class there is no "main pool" to relieve.
        self.largest = set() if largest == set(ranked) and len(ranked) > 1 else largest

    def _spec(self, vendor: str) -> dict:
        plan = self.eff.get(vendor, {}).get("plan")
        return self.tiers["vendors"].get(vendor, {}).get("tiers", {}).get(plan or "", {})

    def callable(self, row: Row) -> bool:
        vendor, model, _ = row
        info = self.eff.get(vendor)
        if info is None:
            return True  # a vendor omnilane routes but this profile does not track
        if info.get("plan") == "none":
            return False
        fam = family(vendor, model)
        spec = self._spec(vendor)
        if spec:
            return fam in spec.get("routed_models", [])
        listed = info.get("models_available") or []
        if listed:
            return fam in listed or any(m.startswith(fam) for m in listed)
        return True  # tier unknown and nothing listed: do not exclude what cannot be checked

    def pool(self, row: Row) -> str:
        vendor, model, _ = row
        if vendor in self.assumed:
            return "assumed"
        spec = self._spec(vendor)
        capped = spec.get("capped_models", {}).get(family(vendor, model))
        return capped or self.eff.get(vendor, {}).get("pool_class") or "unknown"

    def may_head(self, lane: str, row: Row) -> Tuple[bool, str]:
        if not self.callable(row):
            return False, "not callable on the user's tier"
        if row[0] in self.assumed:
            return True, "plan unknown; planned as the shipped top tier"
        if lane in HIGH_VOLUME and self.pool(row) in ("small", "unknown"):
            return False, f"{self.pool(row)} pool may not head a high-volume lane"
        if lane in PURPOSE_BOUND and row[0] in self.largest:
            return False, f"purpose-bound lane needs a head outside the largest pool ({row[0]})"
        if self._spec(row[0]).get("capped_models", {}).get(family(row[0], row[1])):
            # A capped model counts as a small pool: barred from high-volume lanes, allowed elsewhere.
            return True, "capped model (counted as a small pool); allowed because the lane is not high-volume"
        return True, "ok"


def registry_row_to_chain(row: dict) -> Row:
    if row["vendor"] == "gemini":
        return ("gemini", f"{row['model']}-{row['effort']}", "-")
    return (row["vendor"], row["model"], row["effort"])


def latest_extract() -> Optional[Path]:
    found = sorted(REPO.glob("docs/reports/aa-v*-extract-*.json"),
                   key=lambda p: (re.search(r"(\d{4}-\d{2}-\d{2})", p.name).group(1), p.name))
    plain = [p for p in found if re.fullmatch(r"aa-v[\d.]+-extract-\d{4}-\d{2}-\d{2}\.json", p.name)]
    return (plain or found or [None])[-1]


def plan_lanes(profile: Profile, routing: Path, registry: Path, extract: Path) -> List[dict]:
    rows = json.loads(registry.read_text(encoding="utf-8"))["scored_configs"]
    records = json.loads(extract.read_text(encoding="utf-8"))["records"]
    max_score = max(r["score"] for r in rows)
    pool = [r for r in aa.value_pool(rows) if profile.callable(registry_row_to_chain(r))]
    out = []
    for lane, (shipped, off, _raw) in parse_routing(routing).items():
        ok, why = profile.may_head(lane, shipped[0]) if shipped else (False, "empty")
        if ok:
            out.append({"lane": lane, "override": False, "head": list(shipped[0]),
                        "reason": "shipped head fits the user's tiers" + (f" ({why})" if why != "ok" else "")})
            continue
        if lane in aa.VALUE_LANES:
            picks = [registry_row_to_chain(r) for r in aa.value_picks(lane, pool, records, max_score)[0]]
            basis = f"value rule ({aa.VALUE_LANES[lane][0]}) on callable rows"
        else:
            picks = []
            basis = "shipped purpose order, callable rows only"
        candidates = picks + [r for r in shipped if r not in picks and profile.callable(r)]
        heads = [r for r in candidates if profile.may_head(lane, r)[0]]
        chain = heads + [r for r in candidates if r not in heads]
        if not heads or chain == shipped:
            # Never write a degraded or merely re-ordered line when no better head exists.
            kept = "no row may head" if chain else "no callable row"
            item = {"lane": lane, "override": False, "head": list(shipped[0]) if shipped else None,
                    "reason": f"{kept}; shipped line kept ({why})" if chain != shipped
                    else "rebuilt line equals the shipped line"}
            if shipped and not profile.callable(shipped[0]):
                item["head_callable"] = False
            out.append(item)
            continue
        out.append({"lane": lane, "override": True, "head": list(chain[0]), "chain": [list(r) for r in chain],
                    "off": off, "reason": f"shipped head {' '.join(shipped[0])}: {why}; {basis}"})
    return out


def _tiers_text(eff: Dict[str, dict], profile: Optional[Profile] = None) -> str:
    parts = []
    for vendor, info in sorted(eff.items()):
        plan = info.get("plan") or "unknown"
        if profile and vendor in profile.assumed:
            plan += f"(planned as {profile.assumed[vendor] or 'top tier'})"
        parts.append(f"{vendor}={plan}")
    return " ".join(parts)


def render(plan: List[dict], eff: Dict[str, dict], profile: Optional[Profile] = None) -> str:
    """Reproducible: the same tiers and plan give the same bytes (no timestamp)."""
    body = [f"# Tiers: {_tiers_text(eff, profile)}",
            "# Lanes not listed keep the shipped routing.yaml line. Regenerate with "
            "`omnilane subscription plan --apply`; edit by hand only after deleting the first line.", ""]
    for item in plan:
        if not item["override"]:
            continue
        chain = " | ".join(" ".join(r) for r in item["chain"]) + (" | off" if item.get("off") else "")
        body.append(f"{item['lane']}: {chain} # subscription plan: {item['reason']}")
    text = "\n".join(body) + "\n"
    return MARKER + hashlib.sha256(text.encode("utf-8")).hexdigest() + "\n" + text


def is_generated(text: str) -> bool:
    """True only for a file this tool wrote and nobody edited since: marker line plus matching body hash."""
    first, sep, rest = text.partition("\n")
    match = MARKER_RE.match(first)
    return bool(match and sep and hashlib.sha256(rest.encode("utf-8")).hexdigest() == match.group(1))


def _dispatch_env(home: Path, candidate: Optional[Path] = None) -> Dict[str, str]:
    env = dict(os.environ, OMNILANE_HOME=str(home))
    if candidate is not None:
        env["OMNILANE_CONFIGURE_VALIDATE_FILE"] = str(candidate)
    return env


def validate_candidate(home: Path, candidate: Path) -> Tuple[bool, List[str]]:
    """`dispatch.sh --validate` on the candidate before it is published. FAIL lines or exit 2 reject it;
    availability warnings (exit 4: a CLI not installed here) do not."""
    try:
        done = subprocess.run(["bash", str(REPO / "scripts" / "dispatch.sh"), "--validate"],
                              env=_dispatch_env(home, candidate), stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=120, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return False, [f"validate did not run ({type(exc).__name__})"]
    fails = [line for line in done.stdout.splitlines() if line.startswith("FAIL ")]
    return done.returncode in (0, 4) and not fails, fails or [f"dispatch.sh --validate exit {done.returncode}"]


def dry_run_lanes(lanes: List[str], home: Optional[Path] = None) -> List[str]:
    """Lanes that fail to resolve through the real dispatcher with the new local file."""
    failed = []
    env = _dispatch_env(home or sd.omnilane_home())
    for lane in lanes:
        try:
            done = subprocess.run(["bash", str(REPO / "scripts" / "dispatch.sh"), "--json", "--explain", lane],
                                  env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                  timeout=120, check=False)
            data = json.loads(done.stdout or "{}")
            ok = done.returncode == 0 and data.get("ok") and any("status=selected" in l for l in data.get("lines", []))
        except (OSError, ValueError, subprocess.SubprocessError):
            ok = False
        if not ok:
            failed.append(lane)
    return failed


def _publish(src: Path, dest: Path) -> None:
    os.chmod(src, 0o600)
    os.replace(src, dest)


def apply(text: str, lanes: List[str]) -> int:
    home = sd.omnilane_home()
    local = home / "routing.local.yaml"
    existing = local.read_text(encoding="utf-8") if local.exists() else None
    hand_written = existing is not None and not is_generated(existing)
    if not lanes and (existing is None or hand_written):
        print("nothing to write: every lane keeps the shipped line"
              + (f"; {local} (written by hand) is left as it is" if hand_written else ""))
        return 0
    if local.is_symlink():
        print(f"omnilane subscription plan: {local} is a symbolic link; not replaced. Replace it with a regular "
              "file (or remove the link) and run --apply again.", file=sys.stderr)
        return 3
    if hand_written:
        print(f"omnilane subscription plan: {local} was written or edited by hand; not replaced.\n"
              "  To use the plan, copy the lane lines below into that file (one line per lane; a lane already\n"
              "  there must be replaced, not duplicated), or move the file aside and run --apply again.\n",
              file=sys.stderr)
        print("".join(l + "\n" for l in text.splitlines()[1:] if re.match(r"^[a-z][a-z-]*:", l)) or "(no lane lines)",
              file=sys.stderr, end="")
        return 3
    if existing == text:
        print(f"{local} is already up to date")
        return 0
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".routing.local.", suffix=".yaml", dir=str(home))
    tmp = Path(tmp_name)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)
    ok, problems = validate_candidate(home, tmp)
    if not ok:
        tmp.unlink()
        print("omnilane subscription plan: generated table failed `dispatch.sh --validate`; nothing written:\n  "
              + "\n  ".join(problems), file=sys.stderr)
        return 1
    backup = None
    if existing is not None:
        backup = home / f"routing.local.yaml.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        shutil.copy2(local, backup)
    _publish(tmp, local)
    failed = dry_run_lanes(lanes, home)
    if failed:
        if backup:
            restore = Path(tempfile.mkstemp(prefix=".routing.local.", suffix=".yaml", dir=str(home))[1])
            shutil.copy2(backup, restore)
            _publish(restore, local)
        else:
            local.unlink()
        print(f"omnilane subscription plan: lanes failed to resolve, previous file restored: {', '.join(failed)}",
              file=sys.stderr)
        return 1
    print(f"wrote {local}" + (f" (backup {backup})" if backup else "") + f"; {len(lanes)} lanes resolve")
    return 0


def main(argv: List[str], tiers: Optional[dict] = None) -> int:
    tiers = tiers or sd.load_tiers()
    extract = latest_extract()
    if "--extract" in argv:
        index = argv.index("--extract") + 1
        if index >= len(argv):
            print("usage: omnilane subscription plan [--json] [--apply] [--extract FILE]", file=sys.stderr)
            return 2
        extract = Path(argv[index])
    if extract is None or not extract.is_file():
        print(f"omnilane subscription plan: benchmark extract not found ({extract or 'docs/reports/aa-v*-extract-*.json'})",
              file=sys.stderr)
        return 2
    eff = sd.effective(sd.detect(tiers=tiers), sd.load_declared(), tiers)
    profile = Profile(eff, tiers)
    plan = plan_lanes(profile, REPO / "routing.yaml", REPO / "config" / "aa-model-policy.json", extract)
    text = render(plan, eff, profile)
    overrides = {v: {"declared": i["plan"], "detected": i["overrides_detected"]}
                 for v, i in sorted(eff.items()) if i.get("overrides_detected")}
    if "--json" in argv:
        print(json.dumps({"tiers": {v: i.get("plan") for v, i in eff.items()}, "planned_as": profile.assumed,
                          "declared_overrides_detected": overrides,
                          "largest_pool": sorted(profile.largest), "extract": extract.name, "lanes": plan},
                         indent=2, ensure_ascii=False))
    else:
        for vendor, pair in overrides.items():
            print(f"note: {vendor}: the declared tier {pair['declared']} overrides the detected tier "
                  f"{pair['detected']} (`omnilane subscription set {vendor}=auto` to use detection)")
        for item in plan:
            state = "override" if item["override"] else "keep"
            if item.get("head_callable") is False:
                state = "keep (head not callable; no row may replace it)"
            print(f"{item['lane']}: {state} head={' '.join(item['head'] or [])} — {item['reason']}")
        print("\n--- local lines (" + ("applying" if "--apply" in argv else "not written; add --apply") + ") ---")
        print(text, end="")
    if "--apply" in argv:
        return apply(text, [i["lane"] for i in plan if i["override"]])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
