#!/usr/bin/env python3
"""Detect, declare and show the user's vendor subscriptions (read-only detection).

Detection reads only local files and the vendors' own free listing commands; it never
sends a model request. Unknown or unreadable values are reported as `unknown`, never
guessed. A declaration (`omnilane subscription set`) overrides detection.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional

REPO = Path(__file__).resolve().parents[2]
TIERS_FILE = REPO / "config" / "subscription-tiers.json"
VENDORS = ("claude", "codex", "gemini", "grok")
LIST_TIMEOUT = 20
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")

Runner = Callable[[List[str]], Optional[str]]


def load_tiers(path: Path = TIERS_FILE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_tier(tiers: dict, vendor: str, name: Optional[str]) -> Optional[str]:
    """Canonical tier id for a tier name or alias; None when the data has no such tier."""
    if not name:
        return None
    for tier_id, spec in tiers["vendors"].get(vendor, {}).get("tiers", {}).items():
        if name == tier_id or name in spec.get("aliases", []):
            return tier_id
    return None


def omnilane_home() -> Path:
    return Path(os.environ.get("OMNILANE_HOME") or Path.home() / ".omnilane")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_runner(argv: List[str]) -> Optional[str]:
    """Run a vendor's listing command; None when the binary is missing or it fails."""
    if shutil.which(argv[0]) is None:
        return None
    try:
        done = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=LIST_TIMEOUT, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    return ANSI.sub("", done.stdout)


def _result(plan, pool_class, source, models, confidence, note=None) -> dict:
    out = {"plan": plan or "unknown", "pool_class": pool_class or "unknown", "source": source,
           "as_of": _now(), "models_available": sorted(set(models)), "confidence": confidence}
    if note:
        out["note"] = note
    return out


def _tier_info(tiers: dict, vendor: str, tier_id: Optional[str]):
    spec = tiers["vendors"].get(vendor, {}).get("tiers", {}).get(tier_id or "", {})
    return spec.get("pool_class"), spec.get("routed_models", [])


def _claude_config(home: Path, env: Optional[Dict[str, str]]) -> Path:
    """`$CLAUDE_CONFIG_DIR/.claude.json` when that variable is set and the file exists, else `~/.claude.json`."""
    config_dir = (env or {}).get("CLAUDE_CONFIG_DIR")
    if config_dir and (Path(config_dir) / ".claude.json").is_file():
        return Path(config_dir) / ".claude.json"
    return home / ".claude.json"


def detect_claude(home: Path, tiers: dict, env: Optional[Dict[str, str]] = None) -> dict:
    path = _claude_config(home, env)
    shown = "$CLAUDE_CONFIG_DIR/.claude.json" if path.parent != home else "~/.claude.json"
    source = f"{shown} oauthAccount.organizationType/organizationRateLimitTier"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return _result(None, None, source, [], "none", f"{shown} missing or unreadable")
    account = data.get("oauthAccount") if isinstance(data, dict) else None
    if not isinstance(account, dict):
        return _result(None, None, source, [], "none", f"{shown} has no usable oauthAccount object")
    org_type = account.get("organizationType")
    rate_tier = account.get("organizationRateLimitTier")
    org_type = org_type if isinstance(org_type, str) else None
    rate_tier = rate_tier if isinstance(rate_tier, str) else None
    name = None
    match = re.match(r"^default_claude_(max_\d+x|pro)$", rate_tier or "")
    if match:
        name = match.group(1)
    elif org_type == "claude_pro":
        name = "pro"
    tier_id = resolve_tier(tiers, "claude", name)
    pool, models = _tier_info(tiers, "claude", tier_id)
    confidence = "high" if tier_id and rate_tier else ("low" if tier_id else "none")
    note = None if tier_id else f"{shown}: organizationType/organizationRateLimitTier missing, not text, or not a known tier"
    return _result(tier_id, pool, source, models, confidence, note)


def _jwt_payload(token: str) -> dict:
    part = token.split(".")[1]
    part += "=" * (-len(part) % 4)
    return json.loads(base64.urlsafe_b64decode(part.encode("ascii")))


def detect_codex(home: Path, tiers: dict, env: Optional[Dict[str, str]] = None) -> dict:
    codex_home = (env or {}).get("CODEX_HOME")
    path = Path(codex_home) / "auth.json" if codex_home else home / ".codex" / "auth.json"
    shown = "$CODEX_HOME/auth.json" if codex_home else "~/.codex/auth.json"
    source = f"{shown} id_token claim https://api.openai.com/auth.chatgpt_plan_type"
    try:
        auth = json.loads(path.read_text(encoding="utf-8"))
        claim = _jwt_payload(auth["tokens"]["id_token"]).get("https://api.openai.com/auth") or {}
        plan_type = claim.get("chatgpt_plan_type")
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, UnicodeDecodeError):
        # Never echo the token or the exception text, which may quote it.
        return _result(None, None, source, [], "none", f"{shown} missing or claim unreadable")
    plan_type = plan_type if isinstance(plan_type, str) else None
    tier_id = resolve_tier(tiers, "codex", plan_type)
    pool, models = _tier_info(tiers, "codex", tier_id)
    note = "the id_token claim can be stale; declare the tier with `omnilane subscription set codex=...`"
    if plan_type and not tier_id:
        note = f"plan type {plan_type[:40]!r} is not a tier in the shipped data; declare it"
    return _result(tier_id, pool, source, models, "medium" if tier_id else "low", note)


def _ids(text: Optional[str], pattern: str) -> List[str]:
    return sorted(set(re.findall(pattern, text or "")))


def detect_gemini(tiers: dict, run: Runner) -> dict:
    listing = run(["agy", "models"])
    if listing is None:
        return _result(None, None, "`agy models`", [], "none", "agy missing, signed out or failed")
    families = sorted({re.sub(r"-(low|medium|high|xhigh)$", "", m)
                       for m in _ids(listing, r"\bgemini-[0-9][0-9a-z.\-]*")})
    return _result(None, None, "`agy models`", families, "low", "no plan name is exposed; capability-based")


def detect_grok(tiers: dict, run: Runner) -> dict:
    listing = run(["grok", "models"])
    if listing is None:
        return _result(None, None, "`grok models`", [], "none", "grok missing, signed out or failed")
    families = _ids(listing, r"\bgrok-[0-9][0-9a-z.\-]*")
    return _result(None, None, "`grok models`", families, "low",
                   "the grok CLI does not show the plan; capability-based")


def _guarded(vendor: str, source: str, probe: Callable[[], dict]) -> dict:
    """A detector that fails on an unexpected shape reports `unknown` instead of aborting."""
    try:
        return probe()
    except Exception as exc:  # noqa: BLE001 - detection must never crash the command
        return _result(None, None, source, [], "none", f"{vendor} source unusable ({type(exc).__name__})")


def detect(home: Optional[Path] = None, run: Runner = default_runner, tiers: Optional[dict] = None,
           env: Optional[Dict[str, str]] = None) -> Dict[str, dict]:
    """Explicit `home` (tests) ignores CLAUDE_CONFIG_DIR / CODEX_HOME unless `env` is also given."""
    if home is None:
        home, env = Path.home(), (dict(os.environ) if env is None else env)
    tiers = tiers or load_tiers()
    return {"claude": _guarded("claude", "~/.claude.json", lambda: detect_claude(home, tiers, env)),
            "codex": _guarded("codex", "~/.codex/auth.json", lambda: detect_codex(home, tiers, env)),
            "gemini": _guarded("gemini", "`agy models`", lambda: detect_gemini(tiers, run)),
            "grok": _guarded("grok", "`grok models`", lambda: detect_grok(tiers, run))}


# --- declarations ---------------------------------------------------------------

def store_path() -> Path:
    return omnilane_home() / "subscription.json"


def load_declared() -> Dict[str, str]:
    try:
        data = json.loads(store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    declared = data.get("declared") if isinstance(data, dict) else None
    out = {}
    for vendor, tier in (declared if isinstance(declared, dict) else {}).items():
        if vendor not in VENDORS:
            continue
        # Same rule as `set`: a declared value lands in the generated file's header.
        if isinstance(tier, str) and re.fullmatch(r"[a-z0-9_]+", tier):
            out[vendor] = tier
        else:
            print(f"omnilane subscription: ignoring the declared {vendor} tier in {store_path()}: "
                  "not a tier name ([a-z0-9_]+)", file=sys.stderr)
    return out


def save_declared(declared: Dict[str, str]) -> Path:
    home = omnilane_home()
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(home, 0o700)
    path = store_path()
    body = json.dumps({"schema_version": 1, "declared": dict(sorted(declared.items())), "updated": _now()},
                      indent=2, sort_keys=True) + "\n"
    fd, tmp = tempfile.mkstemp(prefix=".subscription.", dir=str(home))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(body)
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return path


def parse_assignments(args: List[str], tiers: dict) -> Dict[str, Optional[str]]:
    """VENDOR=TIER pairs; an empty TIER or `auto` clears the declaration."""
    out: Dict[str, Optional[str]] = {}
    for arg in args:
        vendor, sep, tier = arg.partition("=")
        if not sep or vendor not in VENDORS or not re.fullmatch(r"[a-z0-9_]*", tier):
            raise ValueError(f"expected VENDOR=TIER with VENDOR in {', '.join(VENDORS)}: {arg!r}")
        if tier in ("", "auto"):
            out[vendor] = None
            continue
        canonical = resolve_tier(tiers, vendor, tier)
        known = tiers["vendors"].get(vendor, {}).get("tiers", {})
        if canonical is None and known and tier != "none":
            raise ValueError(f"unknown {vendor} tier {tier!r}; known: {', '.join(sorted(known))}, none")
        out[vendor] = canonical or tier
    return out


def effective(detected: Dict[str, dict], declared: Dict[str, str], tiers: dict) -> Dict[str, dict]:
    """Per vendor: declared tier wins over detection."""
    out = {}
    for vendor in VENDORS:
        det = detected.get(vendor) or _result(None, None, "not detected", [], "none")
        if vendor in declared:
            tier_id = resolve_tier(tiers, vendor, declared[vendor]) or declared[vendor]
            pool, models = _tier_info(tiers, vendor, tier_id)
            out[vendor] = {"plan": tier_id, "pool_class": pool or "unknown", "source": "declared",
                           "models_available": models or det.get("models_available", []),
                           "confidence": "declared"}
            if det.get("plan") not in (None, "unknown", tier_id):
                out[vendor]["overrides_detected"] = det["plan"]
        else:
            out[vendor] = det
    return out


def main(argv: List[str]) -> int:
    usage = ("usage: omnilane subscription detect [--json] | show [--json] | set VENDOR=TIER ... | "
             "plan [--json] [--apply] [--extract FILE]")
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(usage)
        return 0 if argv else 2
    command, rest = argv[0], argv[1:]
    tiers = load_tiers()
    if command == "detect":
        result = detect(tiers=tiers)
        if "--json" in rest:
            print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
        else:
            for vendor, info in result.items():
                print(f"{vendor}: plan={info['plan']} pool={info['pool_class']} confidence={info['confidence']} "
                      f"source={info['source']} models={','.join(info['models_available']) or '-'}"
                      + (f" ({info['note']})" if info.get("note") else ""))
        return 0
    if command == "show":
        declared = load_declared()
        if "--json" in rest:
            print(json.dumps({"declared": declared, "file": str(store_path())}, indent=2, sort_keys=True))
        else:
            print(f"declared ({store_path()}):" + ("" if declared else " none"))
            for vendor, tier in sorted(declared.items()):
                print(f"  {vendor}={tier}")
        return 0
    if command == "set":
        try:
            changes = parse_assignments(rest, tiers)
        except ValueError as exc:
            print(f"omnilane subscription: {exc}", file=sys.stderr)
            return 2
        if not changes:
            print(usage, file=sys.stderr)
            return 2
        declared = load_declared()
        for vendor, tier in changes.items():
            if tier is None:
                declared.pop(vendor, None)
            else:
                declared[vendor] = tier
        path = save_declared(declared)
        print(f"saved {path}: " + (", ".join(f"{k}={v}" for k, v in sorted(declared.items())) or "no declarations"))
        return 0
    if command == "plan":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import subscription_plan  # noqa: E402
        return subscription_plan.main(rest, tiers)
    print(usage, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
