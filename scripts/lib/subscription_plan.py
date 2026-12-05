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

Out of scope: reordering on live remaining quota, and failover after a quota error.
Nothing is written without `--apply`, and never automatically.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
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
        ranked = {v: POOL_RANK.get(info.get("pool_class") or "unknown", 0) for v, info in eff.items()
                  if (info.get("plan") or "unknown") not in ("unknown", "none")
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
        spec = self._spec(vendor)
        capped = spec.get("capped_models", {}).get(family(vendor, model))
        return capped or self.eff.get(vendor, {}).get("pool_class") or "unknown"

    def may_head(self, lane: str, row: Row) -> Tuple[bool, str]:
        if not self.callable(row):
            return False, "not callable on the user's tier"
        if lane in HIGH_VOLUME and self.pool(row) in ("small", "unknown"):
            return False, f"{self.pool(row)} pool may not head a high-volume lane"
        if lane in PURPOSE_BOUND and row[0] in self.largest:
            return False, f"purpose-bound lane needs a head outside the largest pool ({row[0]})"
        return True, "ok"


def registry_row_to_chain(row: dict) -> Row:
    if row["vendor"] == "gemini":
        return ("gemini", f"{row['model']}-{row['effort']}", "-")
    return (row["vendor"], row["model"], row["effort"])


def latest_extract() -> Path:
    found = sorted(REPO.glob("docs/reports/aa-v*-extract-*.json"),
                   key=lambda p: (re.search(r"(\d{4}-\d{2}-\d{2})", p.name).group(1), p.name))
    plain = [p for p in found if re.fullmatch(r"aa-v[\d.]+-extract-\d{4}-\d{2}-\d{2}\.json", p.name)]
    return (plain or found)[-1]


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
                        "reason": "shipped head fits the user's tiers"})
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
        if not chain:
            out.append({"lane": lane, "override": False, "head": list(shipped[0]) if shipped else None,
                        "reason": f"no callable row; shipped line kept ({why})"})
            continue
        note = "" if heads else "; no row may head, first callable row used"
        out.append({"lane": lane, "override": True, "head": list(chain[0]), "chain": [list(r) for r in chain],
                    "off": off, "reason": f"shipped head {' '.join(shipped[0])}: {why}; {basis}{note}"})
    return out


def render(plan: List[dict], eff: Dict[str, dict]) -> str:
    tiers_text = " ".join(f"{v}={info.get('plan') or 'unknown'}" for v, info in sorted(eff.items()))
    lines = ["# Generated by `omnilane subscription plan --apply` "
             f"({datetime.now().strftime('%Y-%m-%d %H:%M')}) for: {tiers_text}",
             "# Lanes not listed keep the shipped routing.yaml line. Regenerate after changing subscriptions.", ""]
    for item in plan:
        if not item["override"]:
            continue
        chain = " | ".join(" ".join(r) for r in item["chain"]) + (" | off" if item.get("off") else "")
        lines.append(f"{item['lane']}: {chain} # subscription plan: {item['reason']}")
    return "\n".join(lines) + "\n"


def dry_run_lanes(lanes: List[str]) -> List[str]:
    """Lanes that fail to resolve through the real dispatcher with the new local file."""
    failed = []
    for lane in lanes:
        try:
            done = subprocess.run(["bash", str(REPO / "scripts" / "dispatch.sh"), "--json", "--explain", lane],
                                  stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120, check=False)
            data = json.loads(done.stdout or "{}")
            ok = done.returncode == 0 and data.get("ok") and any("status=selected" in l for l in data.get("lines", []))
        except (OSError, ValueError, subprocess.SubprocessError):
            ok = False
        if not ok:
            failed.append(lane)
    return failed


def apply(text: str, lanes: List[str]) -> int:
    home = sd.omnilane_home()
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    local = home / "routing.local.yaml"
    backup = None
    if local.exists():
        backup = home / f"routing.local.yaml.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        shutil.copy2(local, backup)
    local.write_text(text, encoding="utf-8")
    os.chmod(local, 0o600)
    failed = dry_run_lanes(lanes)
    if failed:
        if backup:
            shutil.copy2(backup, local)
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
        extract = Path(argv[argv.index("--extract") + 1])
    eff = sd.effective(sd.detect(tiers=tiers), sd.load_declared(), tiers)
    profile = Profile(eff, tiers)
    plan = plan_lanes(profile, REPO / "routing.yaml", REPO / "config" / "aa-model-policy.json", extract)
    text = render(plan, eff)
    if "--json" in argv:
        print(json.dumps({"tiers": {v: i.get("plan") for v, i in eff.items()}, "largest_pool": sorted(profile.largest),
                          "extract": extract.name, "lanes": plan}, indent=2, ensure_ascii=False))
    else:
        for item in plan:
            state = "override" if item["override"] else "keep"
            print(f"{item['lane']}: {state} head={' '.join(item['head'] or [])} — {item['reason']}")
        print("\n--- local lines (" + ("applying" if "--apply" in argv else "not written; add --apply") + ") ---")
        print(text, end="")
    if "--apply" in argv:
        return apply(text, [i["lane"] for i in plan if i["override"]])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
