#!/usr/bin/env python3
"""Confirm a verified row's model from the dispatch that actually used it.

A vendor CLI update, a runner edit or a probe-engine change no longer costs a
fresh probe sweep. `omnilane resign` re-pins the new executable under the same
approved source and lists the carried rows as pending confirmation. Each real
dispatch then reads the model the CLI reports, with the same evidence the probe
reads, and records what it found here:

    $OMNILANE_HOME/dispatch-confirmation/ledger.jsonl       matches and unknowns
    $OMNILANE_HOME/dispatch-confirmation/mismatch/<row>.json one file per failed row

The two stores fail in opposite directions on purpose. A damaged ledger line
is ignored, so a row falls back to "pending", never to "confirmed". A mismatch
file that cannot be read still refuses its row, because the row named in the
file name is the one that answered with the wrong model. Only a newer probe of
that row (`verified_at` after the mismatch) lifts the refusal.

Nothing here writes the host overlay; dispatch never changes its authority.
"""
from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import sys
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

MATCH, MISMATCH, UNKNOWN, CEILING = "match", "mismatch", "no-model-info", "ceiling-exceeded"
# Grok only: the requested model answered, but another model was billed too.
UNEXPECTED = "unexpected-model"
WITHHELD = (MISMATCH, CEILING, UNEXPECTED)
# mismatches() key meaning "the refusal store exists but cannot be listed": every row is refused.
UNREADABLE = "*"
LEDGER_SCHEMA = 1
# Vendors whose dispatch output names the model that ran (docs/transport-overlay.md).
SUPPORTED = ("claude", "codex", "gemini", "grok")


def home() -> Path:
    return Path(os.environ.get("OMNILANE_HOME") or Path.home() / ".omnilane")


def store(root: Path | None = None) -> Path:
    return (root or home()) / "dispatch-confirmation"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _stamp(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return stamp if stamp.tzinfo is not None else None


def _digest(record: dict) -> str:
    body = {k: v for k, v in record.items() if k != "digest"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def mismatch_path(config_id: str, root: Path | None = None) -> Path:
    return store(root) / "mismatch" / (urllib.parse.quote(config_id, safe="") + ".json")


# ---------------------------------------------------------------- observation

def _claude_models(job_dir: Path, out_name: str) -> tuple[list[str] | None, bool]:
    """modelUsage keys from the single-shot JSON or a thread/live result event.

    Returns (models, provider_error). None means no structured output was kept.
    """
    result = job_dir / (out_name + ".result.json")
    events = job_dir / (out_name + ".events.jsonl")
    response = None
    if result.is_file():
        try:
            response = json.loads(result.read_text(errors="replace"))
        except ValueError:
            return None, False
    elif events.is_file():
        for line in events.read_text(errors="replace").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and event.get("type") == "result":
                response = event
    if not isinstance(response, dict):
        return None, False
    if response.get("is_error"):
        return None, True
    usage = response.get("modelUsage")
    return (sorted(usage) if isinstance(usage, dict) and usage else None), False


def _grok_result(job_dir: Path, out_name: str) -> dict:
    """modelUsage keys from the kept `grok -p --output-format json` object.

    The probe judges the same object. An error object (`type: error`) is a
    failed run, not a model answer.
    """
    result = job_dir / (out_name + ".result.json")
    try:
        response = json.loads(result.read_text(errors="replace"))
    except FileNotFoundError:
        return dict(models=None, tier=None, source="no json result kept")
    except (OSError, ValueError):
        return dict(models=None, tier=None, source="json result unreadable")
    if not isinstance(response, dict):
        return dict(models=None, tier=None, source="json result is not an object")
    if response.get("type") == "error":
        return dict(environment=True, models=None, tier=None, source="result.type=error")
    usage = response.get("modelUsage")
    return dict(models=sorted(usage) if isinstance(usage, dict) and usage else None,
                tier="billed-model", source="modelUsage")


def _record_models(text: str) -> list[str] | None:
    import probe
    values = sorted(set(probe.record_values(text)))
    return values or None


def observe(vendor: str, job_dir: Path, out_name: str = "out.txt") -> dict:
    """What the vendor says it ran for this job, judged like the probe judges it."""
    job_dir = Path(job_dir)
    if vendor == "claude":
        models, error = _claude_models(job_dir, out_name)
        if error:
            return dict(environment=True, models=None, tier=None, source="result.is_error")
        return dict(models=models, tier="billed-model", source="modelUsage")
    if vendor == "grok":
        return _grok_result(job_dir, out_name)
    if vendor == "codex":
        import probe
        progress = job_dir / (out_name + ".progress.log")
        if not progress.is_file():
            return dict(models=None, tier=None, source="no progress log")
        codex_home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
        text = probe.codex_record(progress.read_text(errors="replace"), codex_home / "sessions")
        return dict(models=_record_models(text), tier="client-echo",
                    source="rollout" if text else "no rollout (advise runs with --ephemeral)")
    if vendor == "gemini":
        import probe
        pointer = job_dir / (out_name + ".agy-app-root")
        if not pointer.is_file():
            return dict(models=None, tier=None, source="no app root recorded")
        app_root = Path(pointer.read_text().strip())
        text = probe.agy_record(app_root, pointer.stat().st_mtime)
        return dict(models=_record_models(text), tier="client-echo", source="cli.log")
    return dict(models=None, tier=None, source=f"{vendor} output names no model")


def _row(job_dir: Path, vendor: str, model: str, effort: str):
    """The overlay row this job ran under, from the job's own frozen snapshot."""
    try:
        overlay = json.loads((job_dir / "aa-transport-overlay.json").read_text())
    except (OSError, ValueError):
        return None, None, False
    wanted = None if effort in ("", "-") else effort
    mapped = [m for m in overlay.get("mappings", []) if isinstance(m, dict)
              and m.get("identity", {}).get("vendor") == vendor and m.get("runtime_model") == model]
    try:
        target = json.loads((job_dir / "aa-decision.json").read_text()).get("target_config_id")
    except (OSError, ValueError, AttributeError):
        target = None
    # The gate's own row first; then model and effort; then a model mapped by one row
    # only (an operator dispatch may pass an effort the row's selector does not use).
    rows = [m for m in mapped if m.get("config_id") == target] if target else []
    rows = rows or [m for m in mapped if vendor == "gemini" or m.get("runtime_effort") == wanted]
    rows = rows if len(rows) == 1 else (mapped if len(mapped) == 1 else rows)
    pin = next((e.get("sha256") for e in overlay.get("evidence", [])
                if e.get("vendor") == vendor and Path(str(e.get("path"))).name
                and not str(e.get("path")).endswith(".sh")), None)
    row = rows[0] if len(rows) == 1 else None
    carried = overlay.get("dispatch_confirmation")
    carried = carried.get(vendor) if isinstance(carried, dict) else None
    pending = bool(row and isinstance(carried, dict) and row["config_id"] in carried.get("config_ids", []))
    return row, pin, pending


def _higher_models(job_dir: Path, vendor: str, model: str, extras: list[str]) -> list[str]:
    """Extra billed models the registry scores above the requested one."""
    try:
        registry = json.loads((job_dir / "aa-registry.json").read_text())
    except (OSError, ValueError):
        return []
    scores = {}
    for row in registry.get("scored_configs", []):
        if row.get("vendor") == vendor and isinstance(row.get("score"), (int, float)):
            key = row.get("model")
            scores[key] = max(scores.get(key, row["score"]), row["score"])
    target = scores.get(model)
    if target is None:
        return []
    return [m for m in extras if scores.get(m, -1) > target]


def judge(vendor: str, model: str, observed: dict, job_dir: Path | None = None) -> tuple[str, list[str]]:
    models = observed.get("models")
    if not models:
        return UNKNOWN, []
    accepted = {model, f"{model}-build"} if vendor == "grok" else {model}
    if not accepted.intersection(models):
        return MISMATCH, []
    extras = [m for m in models if m not in accepted]
    if vendor == "grok" and extras:
        # The probe accepts only the requested model (or its -build billing
        # name). With --no-subagents Grok bills no helper model, so another key
        # is not this row's verified work: withhold the answer, but do not
        # refuse a row whose own model did answer.
        return UNEXPECTED, extras
    higher = _higher_models(job_dir, vendor, model, extras) if job_dir and extras else []
    return (CEILING, higher) if higher else (MATCH, extras)


# -------------------------------------------------------------------- writing

@contextlib.contextmanager
def _locked(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield fd
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def append(record: dict, root: Path | None = None) -> None:
    record = dict(record, schema=LEDGER_SCHEMA)
    record["digest"] = _digest(record)
    line = (json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n").encode()
    with _locked(store(root) / "ledger.jsonl") as fd:
        os.write(fd, line)


def write_mismatch(record: dict, root: Path | None = None) -> Path:
    path = mismatch_path(record["config_id"], root)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)
    return path


def record(job_dir: Path, rc: int, root: Path | None = None) -> tuple[str, str]:
    """Judge one finished job. Returns (status, message); never raises for bad input."""
    job_dir = Path(job_dir)
    if rc != 0:
        return "skipped", ""
    try:
        meta = json.loads((job_dir / "meta.json").read_text())
    except (OSError, ValueError):
        return "skipped", ""
    vendor, model, effort = meta.get("vendor"), meta.get("model"), meta.get("effort") or ""
    if not isinstance(vendor, str) or not isinstance(model, str) or not model:
        return "skipped", ""
    row, pin, pending = _row(job_dir, vendor, model, effort)
    if row is None:
        return "skipped", ""  # No mapped row (native, unmapped or unconfigured): nothing to confirm.
    observed = observe(vendor, job_dir)
    if observed.get("environment"):
        return "skipped", ""  # A provider error is not a model answer.
    status, extra = judge(vendor, model, observed, job_dir)
    entry = dict(recorded_at=_now(), job_id=job_dir.name, config_id=row["config_id"], vendor=vendor,
                 requested_model=model, status=status, observed_models=observed.get("models") or [],
                 evidence_tier=observed.get("tier"), source=observed.get("source"), cli_sha256=pin,
                 verified_at=row.get("verified_at"))
    if extra:
        entry[{MATCH: "extra_models", UNEXPECTED: "unexpected_models"}.get(status, "higher_models")] = extra
    # Once the verdict withholds the answer, a store that cannot be written must
    # not turn it back into a delivered result. The refusal file goes first: it
    # is what the gate reads.
    marked, unrecorded = False, None
    try:
        if status == MISMATCH:
            write_mismatch(entry, root)
            marked = True
        append(entry, root)
    except (OSError, ValueError, TypeError) as error:
        if status not in WITHHELD:
            raise
        unrecorded = error.__class__.__name__
    if not unrecorded:
        note = ""
    elif marked:
        note = f" The refusal was recorded, but its ledger line could not be written ({unrecorded})."
    else:
        note = f" The confirmation store could not be written ({unrecorded}); this result was not recorded."
    if status == MISMATCH:
        outcome = ("the row is refused until it is re-probed "
                   f"(omnilane resign --vendor {vendor} --full)." if marked else
                   "the refusal could not be recorded, so the row was NOT marked refused this time; "
                   f"run omnilane doctor and fix {store(root)} before relying on this row.")
        return status, (f"omnilane: {row['config_id']} answered as {', '.join(entry['observed_models'])}, "
                        f"not {model}; {outcome} This job's answer was withheld.{note}")
    if status == CEILING:
        return status, (f"omnilane: {row['config_id']} also billed {', '.join(extra)}, which the AA registry "
                        "scores above the requested model; this job's answer was withheld. "
                        f"The row stays pending confirmation.{note}")
    if status == UNEXPECTED:
        return status, (f"omnilane: {row['config_id']} also billed {', '.join(extra)}, which its probe does not "
                        f"accept for {model}; this job's answer was withheld. The row stays pending "
                        f"confirmation.{note}")
    if status == UNKNOWN and pending:
        return status, (f"omnilane: {row['config_id']} model not confirmed: {observed.get('source')}; "
                        "the row stays pending confirmation")
    return status, ""


# ------------------------------------------------------- helper failures
# The helper never blocks a finished job (a broken parser must not refuse
# answers), so its own failures are kept per vendor where status and doctor
# show them. A later judgment for that vendor clears its entry.

def failure_path(vendor: str, root: Path | None = None) -> Path:
    return store(root) / "failure" / (urllib.parse.quote(vendor, safe="") + ".json")


def _vendor_of(job_dir: Path) -> str:
    try:
        vendor = json.loads((Path(job_dir) / "meta.json").read_text()).get("vendor")
    except (OSError, ValueError, AttributeError):
        vendor = None
    return vendor if isinstance(vendor, str) and vendor else "_unknown"


def note_failure(job_dir: Path, error: BaseException, root: Path | None = None) -> None:
    vendor = _vendor_of(job_dir)
    path = failure_path(vendor, root)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as stream:
        json.dump(dict(recorded_at=_now(), vendor=vendor, job_id=Path(job_dir).name,
                       error=error.__class__.__name__, detail=str(error)[:200]), stream)
    os.replace(tmp, path)


def clear_failure(vendor: str, root: Path | None = None) -> None:
    for key in {vendor, "_unknown"}:
        try:
            failure_path(key, root).unlink()
        except FileNotFoundError:
            pass


def failures(root: Path | None = None) -> list[dict]:
    directory = store(root) / "failure"
    try:
        names = sorted(n for n in os.listdir(directory) if n.endswith(".json"))
    except OSError:
        return []
    found = []
    for name in names:
        try:
            item = json.loads((directory / name).read_text())
            if not isinstance(item, dict):
                raise ValueError
        except (OSError, ValueError):
            item = dict(vendor=urllib.parse.unquote(name[:-len(".json")]), error="unreadable record")
        found.append(item)
    return found


# -------------------------------------------------------------------- reading

def ledger(root: Path | None = None) -> list[dict]:
    """Intact ledger records only; a damaged line confirms nothing."""
    path = store(root) / "ledger.jsonl"
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        return []
    good = []
    for line in lines:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict) and item.get("schema") == LEDGER_SCHEMA and item.get("digest") == _digest(item):
            good.append(item)
    return good


def mismatches(root: Path | None = None) -> dict[str, datetime | None]:
    """Refused rows and when they failed. None: unreadable, refuse regardless of age.

    Only a store that does not exist means "no refusals". One that exists but
    cannot be listed returns {UNREADABLE: None}, which refuses every row while
    resign, status and doctor keep reporting instead of failing outright.
    """
    found = {}
    directory = store(root) / "mismatch"
    try:
        names = sorted(os.listdir(directory))
    except FileNotFoundError:
        names = []
    except OSError:
        return {UNREADABLE: None}
    for name in names:
        path = directory / name
        if name.startswith(".") or not name.endswith(".json"):
            continue
        cid = urllib.parse.unquote(name[:-len(".json")])
        try:
            item = json.loads(Path(path).read_text())
            stamp = _stamp(item.get("recorded_at")) if item.get("config_id") == cid else None
        except (OSError, ValueError, AttributeError):
            stamp = None
        found[cid] = stamp
    return found


def refused(cid: str, verified_at, found: dict) -> bool:
    if UNREADABLE in found:
        return True
    if cid not in found:
        return False
    failed, proved = found[cid], _stamp(verified_at)
    return failed is None or proved is None or failed >= proved


def status(overlay: dict, root: Path | None = None) -> dict[str, dict]:
    """Per vendor: rows carried across a tool change, and what dispatch made of them."""
    carried = overlay.get("dispatch_confirmation") if isinstance(overlay, dict) else None
    carried = carried if isinstance(carried, dict) else {}
    records = ledger(root)
    failed = mismatches(root)
    verified = {m.get("config_id"): m.get("verified_at") for m in overlay.get("mappings", [])
                if isinstance(m, dict)}
    report = {}
    broken = failures(root)
    if broken:
        report["_helper_failures"] = dict(mismatched=[], items=broken)
    for vendor, item in sorted(carried.items()):
        if not isinstance(item, dict):
            continue
        since = _stamp(item.get("since"))
        pin = item.get("cli_sha256")
        ids = [cid for cid in item.get("config_ids", []) if isinstance(cid, str)]
        refused_ids = sorted(cid for cid in ids if refused(cid, verified.get(cid), failed))
        # A refused row is refused, whatever an earlier dispatch confirmed.
        confirmed = sorted({r["config_id"] for r in records
                            if r.get("status") == MATCH and r.get("config_id") in ids
                            and r.get("cli_sha256") == pin and since
                            and (_stamp(r.get("recorded_at")) or since) >= since} - set(refused_ids))
        pending = sorted(set(ids) - set(confirmed) - set(refused_ids))
        report[vendor] = dict(reason=item.get("reason"), since=item.get("since"),
                              confirmable=vendor in SUPPORTED, carried=len(ids),
                              confirmed=confirmed, pending=pending, mismatched=refused_ids)
    if UNREADABLE in failed:
        directory = store(root) / "mismatch"
        try:
            # Listable: the marker came from a record file whose name decodes to "*".
            stray = sorted(n for n in os.listdir(directory) if n.endswith(".json")
                           and urllib.parse.unquote(n[:-len(".json")]) == UNREADABLE)
        except OSError:
            stray = []
        report["_store_unreadable"] = dict(mismatched=[], path=str(directory),
                                           stray=[str(directory / n) for n in stray])
        return report
    others = sorted(cid for cid in failed if refused(cid, verified.get(cid), failed)
                    and not any(cid in v.get("mismatched", []) for v in report.values()))
    if others:
        report["_mismatched_elsewhere"] = dict(mismatched=others)
    return report


def describe(report: dict) -> list[str]:
    lines = []
    for vendor, item in report.items():
        if vendor == "_store_unreadable":
            if item.get("stray"):
                lines.append(f"omnilane: {', '.join(item['stray'])} is a refusal record named '*', which names no "
                             "row and refuses every mapped row; remove it if you did not create it "
                             "/ 派工確認紀錄裡有名為 * 的檔，全部列暫停派工")
            else:
                lines.append(f"omnilane: cannot list {item['path']}; every mapped row is refused until it is "
                             "readable again (restore its permissions, e.g. chmod 700) / 無法讀取派工確認紀錄，全部列暫停派工")
            continue
        if vendor == "_helper_failures":
            for failure in item["items"]:
                lines.append(f"omnilane: dispatch confirmation itself failed for {failure.get('vendor')} "
                             f"({failure.get('error')}) at {failure.get('recorded_at', '?')} in job "
                             f"{failure.get('job_id', '?')}; such jobs were delivered unconfirmed and their rows "
                             "stay pending; see that job's model-confirmation.txt "
                             "/ 派工確認程式本身出錯，該次結果未經確認即交回")
            continue
        if vendor.startswith("_"):
            lines.append("omnilane: dispatch found a different model for: " + ", ".join(item["mismatched"]))
            continue
        line = (f"omnilane: {vendor}: {item['carried']} verified row(s) carried from the previous tool "
                f"({item['reason']}); {len(item['confirmed'])} confirmed by dispatch, "
                f"{len(item['pending'])} pending dispatch confirmation / 沿用自前一版工具、待派工確認")
        if not item["confirmable"]:
            line += f"; {vendor} dispatch output names no model, so these stay pending"
        lines.append(line)
        if item["mismatched"] and "_store_unreadable" not in report:
            lines.append(f"omnilane: {vendor}: refused after dispatch answered with another model: "
                         + ", ".join(item["mismatched"]))
    return lines


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) == 3 and argv[0] == "record":
        try:
            outcome, message = record(Path(argv[1]), int(argv[2]))
        except Exception as error:  # noqa: BLE001 - confirmation must never break a finished job
            print(f"omnilane: dispatch model confirmation skipped ({error.__class__.__name__})", file=sys.stderr)
            with contextlib.suppress(Exception):
                note_failure(Path(argv[1]), error)  # visible to status and doctor
            return 0
        if outcome != "skipped":
            with contextlib.suppress(Exception):
                clear_failure(_vendor_of(Path(argv[1])))
        if message:
            print(message, file=sys.stderr)
        return 3 if outcome in WITHHELD else 0
    if len(argv) == 2 and argv[0] == "status":
        try:
            overlay = json.loads(Path(argv[1]).read_text())
        except (OSError, ValueError):
            return 0  # overlay_health already reports an unreadable overlay.
        report = status(overlay)
        lines = describe(report)
        if lines:
            print("; ".join(line.removeprefix("omnilane: ") for line in lines))
        return 1 if any(item.get("mismatched") for item in report.values()) \
            or "_store_unreadable" in report or "_helper_failures" in report else 0
    print("usage: dispatch_confirmation.py record JOB_DIR RC | status OVERLAY", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
