#!/usr/bin/env python3
"""Real-workload suite: check routing-table claims against actual work.

Each suite item is a small self-contained task with a deterministic check. The
runner sends one item to one lane through the normal dispatch path
(`scripts/dispatch.sh --background`, advise mode), waits for the job, scores the
answer and records pass/fail, latency and tokens. The default is a dry-run that
resolves the route and prints what would be sent plus the estimated number of
real requests per vendor; real runs need `--run`, an explicit per-vendor item
cap and an output file. Ctrl-C stops scheduling at once, cancels in-flight jobs and still writes
the partial results file before exiting non-zero.
"""
from __future__ import annotations

import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))

from benchmark import NAME_RE, parse_plan, unique  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUITE = ROOT / "benchmarks" / "real-workloads.tsv"
ID_RE = re.compile(r"^[a-z][a-z0-9-]*$")
CHECKER_RE = re.compile(r"^[a-z][a-z0-9_]*$")
FIXTURE_RE = re.compile(r"\{\{fixture:([a-z0-9-]+(?:\.log)?)\}\}")
JOB_ID_RE = re.compile(r"^[0-9]{8}-[0-9]{6}-[0-9]+-[0-9]+$")
MAX_JOBS = 2
MAX_ITEMS_CEILING = 50
MAX_REPEATS = 5
MAX_REQUESTS_CEILING = 100
TIERS = ("smoke", "hard", "capability")
INTERRUPTED_EXIT = 130
INTERRUPT_STATUSES = (130, -signal.SIGINT)
MAX_TOKENS_CEILING = 4000
CHECKER_TIMEOUT = 90
UNAVAILABLE_EXIT = 3  # checker exit status: cannot run safely on this host, no verdict
# Checkers that run model-written code and therefore need the OS sandbox of benchmarks/checkers/_sandbox.py.
SANDBOXED_CHECKERS = frozenset({"code_cases", "regex_cases"})
STOP = threading.Event()  # set on Ctrl-C: nothing new is sent, in-flight jobs are cancelled


class SuiteError(Exception):
    pass


def fixture_name(name):
    return name if name.endswith(".log") else name + ".txt"


def decode_prompt(raw, fixtures_dir):
    """Undo the TSV escapes, then inline `{{fixture:NAME}}` files."""
    decoded = re.sub(r"\\([nt\\])", lambda m: {"n": "\n", "t": "\t", "\\": "\\"}[m.group(1)], raw)

    def inline(match):
        path = fixtures_dir / fixture_name(match.group(1))
        try:
            return path.read_text(encoding="utf-8").rstrip("\n")
        except OSError as exc:
            raise SuiteError(f"missing fixture {path}: {exc}") from exc

    return FIXTURE_RE.sub(inline, decoded)


def parse_scoring(spec, checkers_dir, where):
    if spec.startswith("regex:"):
        pattern = spec[len("regex:"):]
        try:
            re.compile(pattern)
        except re.error as exc:
            raise SuiteError(f"{where}: invalid regex: {exc}") from exc
        return {"kind": "regex", "pattern": pattern}
    if spec.startswith("checker:"):
        name, _, arg = spec[len("checker:"):].partition(":")
        if not CHECKER_RE.fullmatch(name):
            raise SuiteError(f"{where}: invalid checker name")
        if not (checkers_dir / (name + ".py")).is_file():
            raise SuiteError(f"{where}: checker not found: {name}.py")
        return {"kind": "checker", "name": name, "arg": arg}
    raise SuiteError(f"{where}: scoring must start with regex: or checker:")


def load_suite(path):
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise SuiteError(f"cannot read suite: {path}: {exc}") from exc
    fixtures_dir = path.parent / "fixtures"
    checkers_dir = path.parent / "checkers"
    items, seen = [], set()
    for number, line in enumerate(lines, 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        where = f"{path}:{number}"
        fields = line.split("\t", 6)
        if len(fields) != 7:
            raise SuiteError(f"{where}: expected 7 tab-separated fields")
        item_id, tier, category, lane, cap_text, scoring, prompt = fields
        paired = tier == "capability" and re.fullmatch(r"(?:[WX]0[1-8][ab]|X0[1-7]c)", item_id)
        if not (ID_RE.fullmatch(item_id) or paired) or item_id in seen:
            raise SuiteError(f"{where}: invalid or duplicate id")
        if tier not in TIERS:
            raise SuiteError(f"{where}: tier must be one of {', '.join(TIERS)}")
        if not ID_RE.fullmatch(category):
            raise SuiteError(f"{where}: invalid category")
        if not NAME_RE.fullmatch(lane):
            raise SuiteError(f"{where}: invalid lane")
        try:
            cap = int(cap_text)
        except ValueError as exc:
            raise SuiteError(f"{where}: max_output_tokens must be an integer") from exc
        if not 1 <= cap <= MAX_TOKENS_CEILING:
            raise SuiteError(f"{where}: max_output_tokens must be 1..{MAX_TOKENS_CEILING}")
        if not prompt.strip():
            raise SuiteError(f"{where}: prompt must not be empty")
        expanded = decode_prompt(prompt, fixtures_dir)
        limit = 24000 if tier == "smoke" else 65536
        if len(expanded.encode("utf-8")) > limit:
            raise SuiteError(f"{where}: {tier} prompt exceeds {limit} bytes")
        seen.add(item_id)
        items.append(
            {
                "id": item_id,
                "tier": tier,
                "category": category,
                "lane": lane,
                "max_output_tokens": cap,
                "scoring": parse_scoring(scoring, checkers_dir, where),
                "checkers_dir": checkers_dir,
                "prompt": expanded,
                "fixtures": [fixture_name(name) for name in FIXTURE_RE.findall(prompt)],
            }
        )
    if not items:
        raise SuiteError(f"no items found: {path}")
    return items


def select_items(items, cap):
    """Round-robin tiers in first-seen order, preserving order within a tier."""
    if cap >= len(items):
        return items
    groups = {}
    for item in items:
        groups.setdefault(item["tier"], []).append(item)
    selected = []
    for pos in range(max(map(len, groups.values()), default=0)):
        for group in groups.values():
            if pos < len(group):
                selected.append(group[pos])
                if len(selected) == cap:
                    return selected
    return selected


def select_hard_items(items, cap):
    """Whole units in suite order: variants a and b of an item count as one unit, variant c is a unit of its own.

    A cap inside a pair is rounded down. Asking for one half of a pair, or a cap below one pair, is refused.
    """
    by_id = {item["id"]: item for item in items}
    units = []
    for item in items:
        stem, variant = item["id"][:-1], item["id"][-1]
        if variant == "c":
            units.append([item])
            continue
        other = stem + ("b" if variant == "a" else "a")
        if other not in by_id:
            raise SuiteError(f"{item['id']} only runs together with {other}: ask for both variants")
        if variant == "a":
            units.append([item, by_id[other]])
    selected = []
    for unit in units:
        if len(selected) + len(unit) > cap:
            break
        selected += unit
    if not selected:
        raise SuiteError(f"a limit of {cap} would split {units[0][0]['id']} and {units[0][1]['id']}: use at least 2")
    return selected


def suite_digests(path, items):
    """Hash the entire unfiltered suite, including checker dependencies and expected files."""
    root = path.parent
    files = {path}
    pending = []
    for item in items:
        files.update(root / "fixtures" / name for name in item["fixtures"])
        scoring = item["scoring"]
        if scoring["kind"] == "checker":
            pending.append(root / "checkers" / (scoring["name"] + ".py"))
            if scoring["name"] in {"exact_text", "json_equal"}:
                arg = scoring["arg"]
                if not arg or Path(arg).name != arg:
                    raise SuiteError("invalid expected file name")
                files.add(root / "checkers" / "expected" / arg)
    try:
        while pending:
            source = pending.pop()
            if source in files:
                continue
            files.add(source)
            try:
                tree = ast.parse(source.read_bytes())
            except SyntaxError:
                continue  # the checker will still report its own error
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names = [node.module]
                else:
                    continue
                for name in names:
                    dep = source.parent / (name + ".py")
                    if dep.is_file():
                        pending.append(dep)
        manifest = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in sorted(files, key=lambda p: p.relative_to(root).as_posix())}
    except OSError as exc:
        raise SuiteError(f"cannot hash suite dependency: {exc}") from exc
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    return {"tsv_sha256": manifest[path.name], "suite_sha256": hashlib.sha256(encoded).hexdigest(),
            "suite_files": manifest}


def score_answer(item, answer, grading=None):
    """Return (passed, detail, problem); problem is "", "checker_error" or "unavailable" (never a failed answer)."""
    scoring = item["scoring"]
    checkers_dir = item["checkers_dir"]
    if scoring["kind"] == "regex":
        hit = re.search(scoring["pattern"], answer) is not None
        return hit, "regex matched" if hit else "regex did not match", ""
    checker = checkers_dir / (scoring["name"] + ".py")
    with tempfile.TemporaryDirectory(prefix="omnilane-workload-") as directory:
        response = Path(directory) / "response.txt"
        response.write_text(answer, encoding="utf-8")
        command = [sys.executable, str(checker), str(response)]
        if scoring["arg"]:
            command.append(scoring["arg"])
        try:
            result = subprocess.run(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=CHECKER_TIMEOUT,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return False, "checker timed out", "checker_error"
    if result.returncode == UNAVAILABLE_EXIT:
        tail = result.stderr.decode("utf-8", "replace").strip().splitlines()[-1:] or ["unavailable"]
        return False, tail[0][:240], "unavailable"
    try:
        verdict = json.loads(result.stdout.decode("utf-8", "replace").strip().splitlines()[-1])
        if result.returncode != 0 or not isinstance(verdict.get("pass"), bool):
            raise ValueError("bad verdict")
    except (ValueError, IndexError):
        tail = result.stderr.decode("utf-8", "replace").strip().splitlines()[-1:] or ["no verdict"]
        return False, "checker error: " + tail[0][:160], "checker_error"
    if grading is not None and scoring["name"] in {"capability", "hard_items"}:
        grading.update({k: verdict[k] for k in ("score", "sub_scores", "hard_vetoes")})
    return verdict["pass"], str(verdict.get("detail", ""))[:240], ""


def omnilane_home():
    return Path(os.environ.get("OMNILANE_HOME", str(Path.home() / ".omnilane")))


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _usage_number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _first_usage_number(mapping, *keys):
    if not isinstance(mapping, dict):
        return None
    for key in keys:
        number = _usage_number(mapping.get(key))
        if number is not None:
            return number
    return None


def _prefer_usage_number(primary, fallback):
    return primary if primary is not None else fallback


def _usage_fields_from_mapping(raw):
    """Read Claude-style sidecar JSON and flat/camelCase token fields."""
    if not isinstance(raw, dict):
        raw = {}
    usage = raw.get("usage") if isinstance(raw.get("usage"), dict) else {}
    if not usage and isinstance(raw.get("event"), dict):
        event = raw["event"]
        if isinstance(event.get("usage"), dict):
            usage = event["usage"]
        raw = event if not raw.get("usage") else raw
    return {
        "api_ms": _first_usage_number(raw, "duration_api_ms", "durationApiMs"),
        "input_tokens": _prefer_usage_number(
            _first_usage_number(usage, "input_tokens", "inputTokens"),
            _first_usage_number(raw, "input_tokens", "inputTokens"),
        ),
        "output_tokens": _prefer_usage_number(
            _first_usage_number(usage, "output_tokens", "outputTokens"),
            _first_usage_number(raw, "output_tokens", "outputTokens"),
        ),
        "cache_read_tokens": _prefer_usage_number(
            _first_usage_number(
                usage,
                "cache_read_input_tokens",
                "cached_input_tokens",
                "cacheReadInputTokens",
                "cachedInputTokens",
            ),
            _first_usage_number(raw, "cache_read_input_tokens", "cached_input_tokens"),
        ),
        "cache_creation_tokens": _prefer_usage_number(
            _first_usage_number(
                usage,
                "cache_creation_input_tokens",
                "cache_write_input_tokens",
                "cacheCreationInputTokens",
            ),
            _first_usage_number(raw, "cache_creation_input_tokens", "cache_write_input_tokens"),
        ),
        "cost_usd": _first_usage_number(raw, "total_cost_usd", "totalCostUsd"),
    }


def _turn_completed_payload(obj):
    if not isinstance(obj, dict):
        return None
    if obj.get("type") == "turn.completed":
        return obj
    event = obj.get("event")
    if isinstance(event, dict) and event.get("type") == "turn.completed":
        return event
    return None


def usage_from_progress_log(job_dir):
    """Codex CLI JSONL keeps token counts on the last turn.completed usage object."""
    path = Path(job_dir) / "out.txt.progress.log"
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    last = None
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        payload = _turn_completed_payload(obj)
        if payload is not None:
            last = payload
    if last is None:
        return None
    return _usage_fields_from_mapping(last)


def usage_from_job(job_dir):
    """Read Claude sidecar usage, then Codex turn.completed JSONL when sidecar tokens are absent."""
    raw = read_json(job_dir / "out.txt.result.json")
    fields = _usage_fields_from_mapping(raw)
    if fields["output_tokens"] is None or fields["input_tokens"] is None:
        progress = usage_from_progress_log(job_dir)
        if progress:
            for key, value in progress.items():
                if fields.get(key) is None and value is not None:
                    fields[key] = value
    return fields


def dispatch_args(item, vendor, model, effort, timeout, workdir, background):
    args = ["--mode", "advise", "--vendor", vendor, "--timeout", str(timeout), "--workdir", str(workdir)]
    if background:
        args = ["--background", "--single-shot"] + args
    else:
        args = ["--dry-run"] + args
    if model:
        args += ["--model", model]
    if effort:
        args += ["--effort", effort]
    return args + [item["lane"], item["prompt"]]


def last_line(text):
    lines = [line for line in text.strip().splitlines() if line.strip()]
    return lines[-1][:240] if lines else ""


def plan_item(repo, item, vendor, model, effort, timeout, env):
    """Resolve the route with the same timeout and an empty workdir the real run would use."""
    with tempfile.TemporaryDirectory(prefix="omnilane-workload-plan-") as workdir:
        command = [str(repo / "scripts" / "dispatch.sh")] + dispatch_args(
            item, vendor, model, effort, timeout, workdir, False
        )
        result = subprocess.run(
            command, text=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env=env, timeout=30, check=False,
        )
    if result.returncode != 0:
        return None, last_line(result.stderr) or "dry-run failed"
    plan = parse_plan(result.stdout)
    if plan.get("provider_invoked") != "no":
        return None, "dry-run contract did not confirm provider_invoked=no"
    return plan, ""


def base_record(item, vendor, label, repeat=1):
    return {
        "id": item["id"],
        "tier": item["tier"],
        "repeat": repeat,
        "category": item["category"],
        "lane": item["lane"],
        "vendor": vendor,
        "label": label,
        "max_output_tokens": item["max_output_tokens"],
    }


def cancel_job(jobs_sh, job_id, env):
    """Best effort: stop a background job we no longer want (interrupt, wait timeout)."""
    try:
        subprocess.run(
            [jobs_sh, "cancel", job_id], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, env=env, timeout=30, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        pass


def wait_for_job(jobs_sh, job_id, timeout, env):
    """Run `jobs.sh wait`, polling so Ctrl-C can stop it. Returns (returncode, stdout, problem)."""
    proc = subprocess.Popen(
        [jobs_sh, "wait", job_id, "--timeout", str(timeout + 30)], text=True, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
    )
    deadline = time.monotonic() + timeout + 60
    while True:
        try:
            stdout, _stderr = proc.communicate(timeout=0.5)
            return proc.returncode, stdout, ""
        except subprocess.TimeoutExpired:
            problem = "interrupted" if STOP.is_set() else ("timeout" if time.monotonic() >= deadline else "")
            if problem:
                proc.kill()
                proc.communicate()
                return None, "", problem


def run_item(repo, item, vendor, model, effort, timeout, env, label, repeat=1):
    record = dict(base_record(item, vendor, label, repeat), status="error", passed=False, detail="", job_id=None)
    if STOP.is_set():
        return dict(record, status="cancelled", detail="interrupted before it was sent")
    jobs_sh = str(repo / "scripts" / "jobs.sh")
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="omnilane-workload-run-") as workdir:
        command = [str(repo / "scripts" / "dispatch.sh")] + dispatch_args(
            item, vendor, model, effort, timeout, workdir, True
        )
        try:
            submitted = subprocess.run(
                command, text=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, env=env, timeout=60, check=False,
            )
        except subprocess.TimeoutExpired:
            return dict(record, status="dispatch_error", detail="dispatch submit timed out")
        job_id = last_line(submitted.stdout)
        if submitted.returncode != 0 or not JOB_ID_RE.fullmatch(job_id):
            if STOP.is_set():
                return dict(record, status="cancelled", detail="interrupted while submitting")
            return dict(record, status="unavailable", detail=last_line(submitted.stderr) or "dispatch refused")
        record["job_id"] = job_id
        record["submit_s"] = round(time.monotonic() - started, 3)
        wait_rc, wait_out, problem = wait_for_job(jobs_sh, job_id, timeout, env)
        if not problem and (STOP.is_set() or wait_rc in INTERRUPT_STATUSES):
            problem = "interrupted"  # a terminal Ctrl-C also reached `jobs wait`, which then exits on its own
        if problem:
            cancel_job(jobs_sh, job_id, env)
            latency = round(time.monotonic() - started, 3)
            if problem == "interrupted":
                return dict(record, status="cancelled", detail="interrupted; job cancelled", latency_s=latency)
            return dict(record, status="timeout", detail="wait did not return; job cancelled", latency_s=latency)
    latency = round(time.monotonic() - started, 3)
    record["latency_s"] = latency
    record["wait_s"] = round(latency - record["submit_s"], 3)
    if wait_rc == 124:
        cancel_job(jobs_sh, job_id, env)
        return dict(record, status="timeout", detail="job exceeded the wait limit; job cancelled")
    job_dir = omnilane_home() / "jobs" / job_id
    meta = read_json(job_dir / "meta.json")
    record["model"] = meta.get("model", "-")
    record["effort"] = meta.get("effort", "-")
    record.update(usage_from_job(job_dir))
    exit_match = re.search(r"exit=(\d+)", wait_out)
    if wait_rc != 0 or not exit_match or exit_match.group(1) != "0":
        return dict(record, status="error", detail=f"job did not finish cleanly (wait rc={wait_rc})")
    try:
        answer = (job_dir / "out.txt").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return dict(record, status="error", detail="job produced no out.txt")
    passed, detail, problem = score_answer(item, answer, record)
    record.update(
        status=problem or ("passed" if passed else "failed"),
        passed=bool(passed and not problem),
        detail=detail,
        response_chars=len(answer),
    )
    output_tokens = record.get("output_tokens")
    record["over_cap"] = bool(output_tokens is not None and output_tokens > item["max_output_tokens"])
    return record


def raw_scores(records, scored):
    """Raw 0-100 scores next to the pass count, or {} when no item of the run has them."""
    graded = [r for r in scored if isinstance(r.get("score"), (int, float))]
    if not graded:
        return {}
    parts = {}
    for record in graded:
        for name, points in (record.get("sub_scores") or {}).items():
            if isinstance(points, (int, float)):
                parts.setdefault(record["id"], {}).setdefault(name, []).append(points)
    return {
        "mean_score": round(sum(r["score"] for r in graded) / len(graded), 2),
        "mean_score_over": len(graded),
        "exactly_100": sum(1 for r in graded if r["score"] == 100),
        "component_scores": {item: {name: round(sum(v) / len(v), 2) for name, v in found.items()}
                             for item, found in parts.items()},
        "unscored": [r["id"] for r in records if r["status"] not in ("passed", "failed")],
    }


def summarize(records):
    scored = [r for r in records if r["status"] in ("passed", "failed")]
    passed = sum(1 for r in records if r["status"] == "passed")

    def total(key):
        values = [r[key] for r in records if isinstance(r.get(key), (int, float))]
        return round(sum(values), 6) if values else None

    return {
        "items": len(records),
        "passed": passed,
        "failed": sum(1 for r in records if r["status"] == "failed"),
        "not_scored": len(records) - len(scored),
        "pass_rate_scored": round(100.0 * passed / len(scored), 1) if scored else None,
        **raw_scores(records, scored),
        "latency_s_total": total("latency_s"),
        "input_tokens": total("input_tokens"),
        "output_tokens": total("output_tokens"),
        "cost_usd": total("cost_usd"),
        "over_cap": sum(1 for r in records if r.get("over_cap")),
    }


def per_item_counts(records):
    """Pass counts per item, e.g. {"id": "2/3"}, over scored runs; runs that did not score are listed apart."""
    counts = {}
    for record in records:
        entry = counts.setdefault(record["id"], {"passed": 0, "scored": 0, "not_scored": 0})
        if record["status"] in ("passed", "failed"):
            entry["scored"] += 1
            entry["passed"] += 1 if record["status"] == "passed" else 0
        else:
            entry["not_scored"] += 1
    return {
        key: {"pass_count": f"{v['passed']}/{v['scored']}", "not_scored": v["not_scored"]}
        for key, v in counts.items()
    }


def list_vendors(repo, env):
    result = subprocess.run(
        [str(repo / "scripts" / "dispatch.sh"), "--list"], text=True, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=30, check=False,
    )
    if result.returncode != 0:
        raise SuiteError("cannot list routing: " + (last_line(result.stderr) or "unknown error"))
    vendors = []
    for line in result.stdout.splitlines():
        if ":" not in line:
            continue
        fields = line.split(":", 1)[1].split()
        if fields and NAME_RE.fullmatch(fields[0]) and fields[0] not in {"off", "exec", "vote", "unavailable"}:
            vendors.append(fields[0])
    return unique(vendors)


TSV_COLUMNS = (
    "vendor", "id", "tier", "repeat", "category", "lane", "model", "effort", "status", "passed", "latency_s", "submit_s", "wait_s", "api_ms",
    "input_tokens", "output_tokens", "cache_read_tokens", "cost_usd", "max_output_tokens", "over_cap",
    "job_id", "label", "detail", "score", "sub_scores", "hard_vetoes",
)


def write_results(path, report):
    if path.suffix == ".tsv":
        lines = ["\t".join(TSV_COLUMNS)]
        for vendor in report["vendors"]:
            for record in vendor["results"]:
                cells = []
                for column in TSV_COLUMNS:
                    value = record.get(column)
                    if isinstance(value, (dict, list)):
                        value = json.dumps(value, sort_keys=True)
                    cells.append("" if value is None else str(value).replace("\t", " ").replace("\n", " "))
                lines.append("\t".join(cells))
        text = "\n".join(lines) + "\n"
    else:
        text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="omnilane workload-suite",
        description=(
            "Run real-work check items against routing lanes through the dispatch path. "
            "Default is a dry-run: it resolves routes and prints what would be sent plus the "
            "estimated number of real requests per vendor. Real runs need --run, "
            "--max-items-per-vendor and --out."
        ),
    )
    parser.add_argument("--suite", type=Path, default=DEFAULT_SUITE, metavar="FILE", help="suite TSV")
    parser.add_argument("--item", action="append", default=[], metavar="ID", help="run only this item; repeatable")
    parser.add_argument("--vendor", action="append", default=[], metavar="VENDOR", help="vendor to test; repeatable (required with --run)")
    parser.add_argument("--model", metavar="MODEL", help="override the routed model (one --vendor only)")
    parser.add_argument("--effort", metavar="EFFORT", help="override the routed effort (one --vendor only)")
    parser.add_argument("--run", action="store_true", help="send real requests (default: dry-run, no provider call)")
    parser.add_argument("--tier", choices=TIERS + ("all",), default="all", help="which tier of items to use (default all)")
    parser.add_argument("--repeats", type=int, default=1, metavar="N", help=f"run every item N times, 1..{MAX_REPEATS} (default 1)")
    parser.add_argument("--max-items-per-vendor", type=int, metavar="N", help=f"cap on items per vendor, 1..{MAX_ITEMS_CEILING}; required with --run")
    parser.add_argument("--jobs", type=int, default=1, metavar="N", help=f"parallel items, 1..{MAX_JOBS} (default 1)")
    parser.add_argument("--timeout", type=int, default=300, metavar="SECONDS", help="per-request timeout, 30..1800 (default 300)")
    parser.add_argument("--label", default="", metavar="TEXT", help="free-text tag stored with every result (for example 'lane-pass')")
    parser.add_argument("--out", type=Path, metavar="FILE", help="write results here; .tsv or .json (required with --run)")
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    args = parser.parse_args(argv)
    if not 1 <= args.jobs <= MAX_JOBS:
        parser.error(f"--jobs must be between 1 and {MAX_JOBS}")
    if not 30 <= args.timeout <= 1800:
        parser.error("--timeout must be between 30 and 1800 seconds")
    if args.max_items_per_vendor is not None and not 1 <= args.max_items_per_vendor <= MAX_ITEMS_CEILING:
        parser.error(f"--max-items-per-vendor must be between 1 and {MAX_ITEMS_CEILING}")
    if not 1 <= args.repeats <= MAX_REPEATS:
        parser.error(f"--repeats must be between 1 and {MAX_REPEATS}")
    if (args.model or args.effort) and len(args.vendor) != 1:
        parser.error("--model/--effort need exactly one --vendor")
    if args.run:
        if not args.vendor:
            parser.error("--run needs an explicit --vendor")
        if args.max_items_per_vendor is None:
            parser.error("--run needs an explicit --max-items-per-vendor")
        if args.out is None:
            parser.error("--run needs --out FILE so results are kept")
    return args


def run_vendor(repo, selected, vendor, args, env):
    """Send every (item, repeat) for one vendor. Returns (records, interrupted).

    Ctrl-C sets STOP, drops everything not yet started, lets running items cancel their jobs, and returns
    one record for every planned run so the partial results file is complete.
    """
    work = [(item, repeat) for item in selected for repeat in range(1, args.repeats + 1)]
    records = []
    interrupted = False
    pool = ThreadPoolExecutor(max_workers=args.jobs)
    futures = [
        pool.submit(run_item, repo, item, vendor, args.model, args.effort, args.timeout, env, args.label, repeat)
        for item, repeat in work
    ]
    try:
        for future in futures:
            records.append(future.result())
    except KeyboardInterrupt:
        interrupted = True
        STOP.set()
    finally:
        for future in futures:
            future.cancel()
        while True:
            try:
                pool.shutdown(wait=True, cancel_futures=True)
                break
            except KeyboardInterrupt:
                interrupted = True
                STOP.set()
    if interrupted:
        records = []
        for (item, repeat), future in zip(work, futures):
            if future.cancelled():
                records.append(dict(base_record(item, vendor, args.label, repeat), status="cancelled",
                                    passed=False, detail="interrupted before it was sent", job_id=None))
            else:
                records.append(future.result())
    return records, interrupted


def sandbox_status(items):
    """None when no selected item runs model code; "" when the OS sandbox works; else why it does not."""
    needing = [i for i in items if i["scoring"]["kind"] == "checker" and i["scoring"]["name"] in SANDBOXED_CHECKERS]
    if not needing:
        return None, []
    checkers_dir = needing[0]["checkers_dir"]
    try:
        result = subprocess.run(
            [sys.executable, str(checkers_dir / "_sandbox.py"), "--probe"], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return f"sandbox probe could not run: {exc.__class__.__name__}", [i["id"] for i in needing]
    if result.returncode == 0:
        return "", [i["id"] for i in needing]
    tail = (result.stdout + result.stderr).decode("utf-8", "replace").strip().splitlines()[-1:] or ["unavailable"]
    return tail[0][:240], [i["id"] for i in needing]


def execute(args):
    repo = Path(os.environ.get("OMNILANE_WORKLOAD_REPO", str(ROOT))).resolve()
    dispatch = repo / "scripts" / "dispatch.sh"
    if not (dispatch.is_file() and os.access(dispatch, os.X_OK)):
        raise SuiteError(f"dispatch is not executable: {dispatch}")
    suite_path = args.suite.resolve()
    items = load_suite(suite_path)
    digests = suite_digests(suite_path, items)
    if args.item:
        wanted = unique(args.item)
        known = {item["id"] for item in items}
        unknown = [name for name in wanted if name not in known]
        if unknown:
            raise SuiteError("unknown item id: " + ", ".join(unknown))
        items = [item for item in items if item["id"] in wanted]
    if args.tier != "all":
        items = [item for item in items if item["tier"] == args.tier]
        if not items:
            raise SuiteError(f"no items in tier {args.tier}")
    env = os.environ.copy()
    vendors = unique(args.vendor) or list_vendors(repo, env)
    for vendor in vendors:
        if not NAME_RE.fullmatch(vendor) or vendor in {"off", "exec", "vote"}:
            raise SuiteError(f"unsupported vendor: {vendor}")
    cap = args.max_items_per_vendor if args.max_items_per_vendor is not None else len(items)
    limit_note = ""
    if any(item["scoring"].get("name") == "hard_items" for item in items):
        selected = select_hard_items(items, cap)
        if len(selected) < min(cap, len(items)):
            limit_note = f"limit {cap} rounded down to {len(selected)} so that variants a and b run together"
    else:
        selected = select_items(items, cap)
    requests_per_vendor = len(selected) * args.repeats
    if requests_per_vendor > MAX_REQUESTS_CEILING:
        raise SuiteError(f"{requests_per_vendor} requests per vendor exceeds the ceiling of {MAX_REQUESTS_CEILING}")
    report = {
        "schema_version": 1,
        "command": "workload-suite",
        "mode": "run" if args.run else "dry-run",
        "label": args.label,
        "suite_file": str(suite_path),
        **digests,
        "items_in_suite": len(items),
        "tier": args.tier,
        "repeats": args.repeats,
        "items_per_vendor": len(selected),
        **({"limit_note": limit_note} if limit_note else {}),
        "estimated_real_requests_per_vendor": requests_per_vendor,
        "estimate_note": "one request per item; provider-side retries or lane fallbacks would add more",
        "provider_invoked": False,
        "vendors": [],
    }
    sandbox_reason, sandboxed_ids = sandbox_status(selected)
    if sandbox_reason is not None:
        report["sandbox"] = sandbox_reason or "available"
        report["sandboxed_items"] = sandboxed_ids
        if sandbox_reason and args.run:
            raise SuiteError(
                "these items run model-written code and need the OS sandbox, which is unavailable here "
                f"({sandbox_reason}): {', '.join(sandboxed_ids)}. No request was sent. "
                "Run on macOS, or leave them out with --item."
            )
    had_problem = False
    for vendor in vendors:
        results = []
        if args.run:
            report["provider_invoked"] = True
            results, interrupted = run_vendor(repo, selected, vendor, args, env)
            if interrupted:
                report["interrupted"] = True
                had_problem = True
        else:
            for item in selected:
                plan, error = plan_item(repo, item, vendor, args.model, args.effort, args.timeout, env)
                record = dict(base_record(item, vendor, args.label), prompt_bytes=len(item["prompt"].encode("utf-8")))
                if plan is None:
                    record.update(status="unavailable", detail=error)
                else:
                    record.update(
                        status="planned",
                        resolved_lane=plan.get("lane", item["lane"]),
                        model=plan.get("model", "-"),
                        effort=plan.get("effort", "-"),
                    )
                results.append(record)
        had_problem = had_problem or any(r["status"] not in ("planned", "passed", "failed") for r in results)
        report["vendors"].append(
            {
                "vendor": vendor,
                "requested_items": len(selected),
                "estimated_real_requests": requests_per_vendor,
                "answer_token_budget": sum(item["max_output_tokens"] for item in selected) * args.repeats,
                "summary": dict(summarize(results), per_item=per_item_counts(results)) if args.run else None,
                "results": results,
            }
        )
        if report.get("interrupted"):
            break
    if args.out is not None:
        write_results(args.out, report)
    return report, (INTERRUPTED_EXIT if report.get("interrupted") else (1 if had_problem else 0))


def print_human(report):
    print(f"mode={report['mode']} provider_invoked={'yes' if report['provider_invoked'] else 'no'} "
          f"items_per_vendor={report['items_per_vendor']}")
    if report.get("limit_note"):
        print(f"note: {report['limit_note']}")
    for vendor in report["vendors"]:
        print(f"{vendor['vendor']}: estimated_real_requests={vendor['estimated_real_requests']} "
              f"answer_token_budget={vendor['answer_token_budget']}")
        for record in vendor["results"]:
            shown = f"{record.get('model', '-')}/{record.get('effort', '-')}"
            extra = record.get("detail") or ""
            if record["status"] == "planned":
                extra = f"prompt_bytes={record.get('prompt_bytes')} cap={record['max_output_tokens']}"
            label = record["id"] + (f"#{record['repeat']}" if report["repeats"] > 1 and record["status"] != "planned" else "")
            print(f"  {label:<22} {record['lane']:<16} {record['status']:<12} {shown:<28} {extra}")
        summary = vendor["summary"]
        if summary:
            print("  pass counts: " + ", ".join(f"{k} {v['pass_count']}" for k, v in summary["per_item"].items()))
            print(f"  -> passed {summary['passed']}/{summary['items']} (not scored {summary['not_scored']}), "
                  f"latency {summary['latency_s_total']}s, output_tokens {summary['output_tokens']}")
            if "mean_score" in summary:
                for item, found in summary["component_scores"].items():
                    print(f"  components {item}: " + ", ".join(f"{k} {v:g}" for k, v in found.items()))
                print(f"  -> mean raw score {summary['mean_score']:g} over {summary['mean_score_over']} scored, "
                      f"exactly 100: {summary['exactly_100']}, unscored: {', '.join(summary['unscored']) or 'none'}")


def main(argv=None):
    args = parse_args(argv)
    STOP.clear()
    try:
        report, code = execute(args)
    except SuiteError as exc:
        print(f"omnilane workload-suite: {exc}", file=sys.stderr)
        return 2
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"omnilane workload-suite: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, separators=(",", ":")))
    else:
        print_human(report)
    if report.get("interrupted"):
        print(f"omnilane workload-suite: interrupted; partial results written to {args.out}", file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
