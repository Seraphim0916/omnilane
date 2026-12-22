#!/usr/bin/env python3
"""Re-baseline config/aa-model-policy.json onto a newer AA Intelligence Index.

    fetch   download one AA model page and save the per-model records as an extract
    merge   combine saved page extracts with field-level provenance and conflicts
    build   regenerate the registry from a saved extract (never from the network)
    report  write per-vendor evidence tables and the old-vs-new score diff
    matrix  show, per controller, the first reachable target of every lane
    lanes   print, per lane, each candidate with the measurements the lane is ordered on
    compat-entry
            check (default) or --write the registry's snapshot entry in
            config/transport-compatibility.json

The registry is an approval artifact: build only rewrites the file. Pinning its
sha256 in scripts/lib/aa_policy.py and re-signing the host overlay stay manual.
After compat-entry --write, pin the archive's new sha256 in transport_compat.APPROVED_ARCHIVE_SHA256
and in tests/test_origin_integration.py PROTECTED_SHA256.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from urllib.parse import urlparse

REPO = Path(__file__).resolve().parents[1]
REGISTRY = REPO / "config/aa-model-policy.json"
PAGE = "https://artificialanalysis.ai/models/{slug}"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/140.0 Safari/537.36")
VENDOR_SLUG = re.compile(r"^(gpt|claude|gemini|grok|muse)-")
KEEP = (
    "name", "intelligenceIndex", "intelligenceIndexIsEstimated", "releaseDate", "deprecated",
    "contextWindowTokens", "terminalBench21", "terminalbenchHard", "scicode", "hle", "gpqa",
    "omniscience", "tau2", "lcr", "ifbench", "critpt", "gdpvalNormalized", "itBenchSre",
    "apexAgents", "price1mInputTokens", "price1mOutputTokens", "price1mBlended7To2To1",
    "intelligenceIndexOutputTokensPerTask", "timeToFirstAnswerToken",
    # what routing.yaml orders its lanes on
    "terminalBench40", "automationBenchPartialScore", "tauBanking", "mlcrOverall", "mmmuPro",
    "omniscienceBreakdown", "briefcaseBreakdown", "intelligenceIndexCost", "intelligenceIndexTimePerTask",
    "outputSpeed", "cacheHitPrice", "capabilities", "hleDiamond", "critptAgenticHard",
    "gdpPdfAllPass", "terminalBench41", "terminalBenchScience", "frontiercode20",
)

# Rows this snapshot adds. identity mirrors the sibling rows of the same model.
NEW_ROWS = [
    # (id, vendor, model, effort, reasoning, aa_slug, copy transport/shape from)
    *[(f"claude/claude-{family}-5-6{suffix}", "claude", f"claude-{family}-5-6", effort, "adaptive",
       f"claude-{family}-5-6{suffix}", f"claude/claude-{family}-5-5{suffix}")
      for family in ("opus", "sonnet") for effort in ("max", "xhigh", "high", "medium", "low")
      for suffix in ["" if effort == "max" else f"-{effort}"]],
    *[(f"gemini/gemini-helium{suffix}", "gemini", "gemini-helium", effort, "unspecified",
       f"gemini-helium{suffix}", "gemini/gemini-4-hydrogen-" + ("high" if effort == "xhigh" else effort))
      for effort in ("xhigh", "high", "medium", "low") for suffix in ["" if effort == "xhigh" else f"-{effort}"]],
    ("gemini/gemini-4-argon", "gemini", "gemini-4-argon", "high", "unspecified",
     "gemini-4-argon", "gemini/gemini-3-7-flash"),
    ("grok/grok-4-7", "grok", "grok-4.7", "xhigh", "reasoning", "grok-4-7", "grok/grok-4-6-xhigh"),
    ("grok/grok-4-7-high", "grok", "grok-4.7", "high", "reasoning", "grok-4-7-high", "grok/grok-4-6"),
    ("grok/grok-4-7-low", "grok", "grok-4.7", "low", "reasoning", "grok-4-7-low", "grok/grok-4-6-low"),
    ("claude/claude-sonnet-5-xhigh", "claude", "claude-sonnet-5", "xhigh", "adaptive",
     "claude-sonnet-5-xhigh", "claude/claude-sonnet-5"),
    ("claude/claude-sonnet-5-high", "claude", "claude-sonnet-5", "high", "adaptive",
     "claude-sonnet-5-high", "claude/claude-sonnet-5"),
    ("claude/claude-sonnet-5-medium", "claude", "claude-sonnet-5", "medium", "adaptive",
     "claude-sonnet-5-medium", "claude/claude-sonnet-5"),
    ("claude/claude-sonnet-5-low", "claude", "claude-sonnet-5", "low", "adaptive",
     "claude-sonnet-5-low", "claude/claude-sonnet-5"),
    ("claude/claude-opus-5-5", "claude", "claude-opus-5-5", "max", "adaptive",
     "claude-opus-5-5", "claude/claude-opus-5"),
    ("claude/claude-opus-5-5-xhigh", "claude", "claude-opus-5-5", "xhigh", "adaptive",
     "claude-opus-5-5-xhigh", "claude/claude-opus-5-xhigh"),
    ("claude/claude-opus-5-5-high", "claude", "claude-opus-5-5", "high", "adaptive",
     "claude-opus-5-5-high", "claude/claude-opus-5-high"),
    ("claude/claude-opus-5-5-medium", "claude", "claude-opus-5-5", "medium", "adaptive",
     "claude-opus-5-5-medium", "claude/claude-opus-5-medium"),
    ("claude/claude-opus-5-5-low", "claude", "claude-opus-5-5", "low", "adaptive",
     "claude-opus-5-5-low", "claude/claude-opus-5-low"),
    ("codex/gpt-5-3-codex", "codex", "gpt-5.3-codex", "xhigh", "reasoning",
     "gpt-5-3-codex", "codex/gpt-5-4"),
    # AA names no effort and no reasoning mode for Instant, so both stay unlabelled.
    ("codex/gpt-5-5-instant-06-26", "codex", "gpt-5.5-instant", None, "unspecified",
     "gpt-5-5-instant-06-26", "codex/gpt-5-5-non-reasoning"),
    ("gemini/gemini-3-5-flash-lite", "gemini", "gemini-3.5-flash-lite", "high", "unspecified",
     "gemini-3-5-flash-lite", "gemini/gemini-3-7-flash"),
    ("codex/gpt-oss-120b", "codex", "gpt-oss-120b", "high", "reasoning",
     "gpt-oss-120b", "codex/gpt-5-4"),
    ("codex/gpt-oss-120b-low", "codex", "gpt-oss-120b", "low", "reasoning",
     "gpt-oss-120b-low", "codex/gpt-5-4-low"),
    ("codex/gpt-oss-20b", "codex", "gpt-oss-20b", "high", "reasoning",
     "gpt-oss-20b", "codex/gpt-5-4"),
    ("codex/gpt-oss-20b-low", "codex", "gpt-oss-20b", "low", "reasoning",
     "gpt-oss-20b-low", "codex/gpt-5-4-low"),
    *[(f"codex/gpt-6-{family}" + ("" if effort == "max" else f"-{effort or 'non-reasoning'}"), "codex",
       f"gpt-6-{family}", effort, "non-reasoning" if effort is None else "reasoning",
       f"gpt-6-{family}" + ("" if effort == "max" else f"-{effort or 'non-reasoning'}"),
       f"codex/gpt-5-6-{family}" + ("" if effort == "max" else f"-{effort or 'non-reasoning'}"))
      for family in ("sol", "luna") for effort in ("max", "xhigh", "high", "medium", "low", None)],
    # AA scores Sonnet 5.5 and GPT-6.1 Sol with reasoning only; neither has a non-reasoning row.
    *[(f"claude/claude-sonnet-5-5{suffix}", "claude", "claude-sonnet-5-5", effort, "adaptive",
       f"claude-sonnet-5-5{suffix}", f"claude/claude-sonnet-5{suffix}")
      for effort in ("max", "xhigh", "high", "medium", "low") for suffix in ["" if effort == "max" else f"-{effort}"]],
    # The AA five-effort shape follows Sonnet 5.5, not Haiku 4.5's no-effort row.
    # Sonnet 5.5 low was withdrawn; its max sibling has the same transport shape.
    # All selectors remain unverified pending real host probes.
    *[(f"claude/claude-haiku-5-5{suffix}", "claude", "claude-haiku-5-5", effort, "adaptive",
       f"claude-haiku-5-5{suffix}", "claude/claude-sonnet-5-5" if effort == "low"
       else f"claude/claude-sonnet-5-5{suffix}")
      for effort in ("max", "xhigh", "high", "medium", "low")
      for suffix in ["" if effort == "max" else f"-{effort}"]],
    *[(f"codex/gpt-6-1-sol{suffix}", "codex", "gpt-6.1-sol", effort, "reasoning",
       f"gpt-6-1-sol{suffix}", f"codex/gpt-6-sol{suffix}")
      for effort in ("max", "xhigh", "high", "medium", "low") for suffix in ["" if effort == "max" else f"-{effort}"]],
    # Back in the score table (2026-10-18): the table follows what the vendor offers, not
    # whether one ChatGPT account can call it. No lane lists them in routing.yaml.
    ("codex/gpt-5-4-mini", "codex", "gpt-5.4-mini", "xhigh", "reasoning",
     "gpt-5-4-mini", "codex/gpt-5-4"),
    ("codex/gpt-5-4-mini-medium", "codex", "gpt-5.4-mini", "medium", "reasoning",
     "gpt-5-4-mini-medium", "codex/gpt-5-4"),
    ("codex/gpt-5-4-mini-non-reasoning", "codex", "gpt-5.4-mini", None, "non-reasoning",
     "gpt-5-4-mini-non-reasoning", "codex/gpt-5-4-non-reasoning"),
    # Unlike GPT-6.1 Sol, AA scores GPT-6.1 Terra without reasoning too, and the API
    # accepts reasoning.effort "none"; each row copies its GPT-5.6 Terra sibling's shape.
    *[(f"codex/gpt-6-1-terra{suffix}", "codex", "gpt-6.1-terra", effort,
       "non-reasoning" if effort is None else "reasoning",
       f"gpt-6-1-terra{suffix}", f"codex/gpt-5-6-terra{suffix}")
      for effort in ("max", "xhigh", "high", "medium", "low", None)
      for suffix in ["" if effort == "max" else f"-{effort or 'non-reasoning'}"]],
    # agy (vendor gemini) also hosts Claude. Same AA row as the native Claude config of
    # that model and effort; the selector carries the effort (claude-opus-5-5-medium).
    # agy offers no xhigh/max, and gpt-oss-120b-medium has no AA row, so neither is here.
    *[(f"gemini/{model}-{effort}", "gemini", model, effort, "adaptive", f"{model}-{effort}",
       "gemini/gemini-3-8-flash" + ("" if effort == "high" else f"-{effort}"))
      for model in ("claude-opus-5-5", "claude-sonnet-5-5") for effort in ("high", "medium", "low")],
    *[(f"claude/claude-fable-5-2{suffix}", "claude", "claude-fable-5-2", effort, "adaptive",
       f"claude-fable-5-2{suffix}", f"claude/claude-fable-5-1{suffix}")
      for effort in ("max", "xhigh", "high", "medium", "low") for suffix in ["" if effort == "max" else f"-{effort}"]],
    # Gemini 4 Carbon left reference_configs on 2026-11-12: Google opened it to AI Ultra in
    # Antigravity and agy 1.5.5 ships Low/Medium/High. Unlike Argon, AA scores each effort,
    # so the effort-encoded selector (gemini-4-carbon-medium) is built like the Flash rows.
    *[(f"gemini/gemini-4-carbon{suffix}", "gemini", "gemini-4-carbon", effort, "unspecified",
       f"gemini-4-carbon{suffix}", "gemini/gemini-3-8-flash" + suffix)
      for effort in ("high", "medium", "low") for suffix in ["" if effort == "high" else f"-{effort}"]],
    # Gemini 4 Hydrogen (2026-11-13): AA's unsuffixed page is the xhigh thinking level, the top
    # one, so it takes the unsuffixed id like Carbon high. agy 1.5.7 listed the four selectors on 2026-11-13:
    # gemini-4-hydrogen-{xhigh,high,medium,low}; agy has no Flash xhigh, so xhigh copies Flash high.
    *[(f"gemini/gemini-4-hydrogen{suffix}", "gemini", "gemini-4-hydrogen", effort, "unspecified",
       f"gemini-4-hydrogen{suffix}", "gemini/gemini-3-8-flash" + ("" if effort in ("xhigh", "high") else suffix))
      for effort in ("xhigh", "high", "medium", "low") for suffix in ["" if effort == "xhigh" else f"-{effort}"]],
    # Neon：AA 無後綴列是 xhigh；agy 選取器一律帶思考強度後綴。
    *[(f"gemini/gemini-4-neon{suffix}", "gemini", "gemini-4-neon", effort, "unspecified",
       f"gemini-4-neon{suffix}", "gemini/gemini-3-8-flash" + ("" if effort in ("xhigh", "high") else suffix))
      for effort in ("xhigh", "high", "medium", "low") for suffix in ["" if effort == "xhigh" else f"-{effort}"]],
    # Gemini 4 Argon Medium (2026-11-17): AA v5.0.1 now publishes an independent score for
    # gemini-4-argon-medium (47.60 -> 48), replacing its 2026-11-13 conservative High bound (50).
    ("gemini/gemini-4-argon-medium", "gemini", "gemini-4-argon", "medium", "unspecified",
     "gemini-4-argon-medium", "gemini/gemini-3-8-flash-medium"),
    # GPT-6.2 Astra and GPT-6.2 Sol (2026-11-18): OpenAI API and Codex reject reasoning.effort
    # "none", and AA v5.0.1 scores the five reasoning efforts (max/xhigh/high/medium/low).
    *[(f"codex/gpt-6-2-astra{suffix}", "codex", "gpt-6.2-astra", effort, "reasoning",
       f"gpt-6-2-astra{suffix}", f"codex/gpt-6-astra{suffix}")
      for effort in ("max", "xhigh", "high", "medium", "low") for suffix in ["" if effort == "max" else f"-{effort}"]],
    *[(f"codex/gpt-6-2-sol{suffix}", "codex", "gpt-6.2-sol", effort, "reasoning",
       f"gpt-6-2-sol{suffix}", f"codex/gpt-6-1-sol{suffix}")
      for effort in ("max", "xhigh", "high", "medium", "low") for suffix in ["" if effort == "max" else f"-{effort}"]],
    # GPT-6.3 Astra (2026-12-13): AA v5.0.2 scores the five reasoning efforts (max/xhigh/high/medium/low);
    # persistent has no ordinary reasoning selector and stays in reference_configs.
    *[(f"codex/gpt-6-3-astra{suffix}", "codex", "gpt-6.3-astra", effort, "reasoning",
       f"gpt-6-3-astra{suffix}", f"codex/gpt-6-2-astra{suffix}")
      for effort in ("max", "xhigh", "high", "medium", "low") for suffix in ["" if effort == "max" else f"-{effort}"]],
]
# AA comparison rows without a usable transport are kept in
# reference_configs for comparison, like gemini-3-1-pro-preview, so no lane, alias
# or caller resolves to them. (config id, vendor, model, effort, reasoning, AA slug, reason)
REFERENCE_ROWS: list[tuple] = [
    ("gemini/gemini-helium-minimal", "gemini", "gemini-helium", "minimal", "unspecified",
     "gemini-helium-minimal", "AA comparison only. No Minimal selector in agy 1.6.0."),
    *[(f"muse/{slug}", "muse", slug, effort, "reasoning", slug,
       "AA comparison only. This registry has no Muse transport.")
      for slug, effort in (("muse-wonder-full", "max"), ("muse-wonder", "max"),
                           ("muse-wonder-high", "high"), ("muse-ember-1-1", "max"))],
    ("codex/gpt-6-3-astra-persistent", "codex", "gpt-6.3-astra", "persistent", "reasoning",
     "gpt-6-3-astra-persistent",
     "OpenAI persistent reasoning omits reasoning.effort and runs multi-hour background jobs; retained as an AA comparison only"),
    ("muse/muse-spark-1-3", "muse", "muse-spark-1.3", "max", "reasoning",
     "muse-spark-1-3",
     "The free desktop seat identifies Muse Spark 1.3. Its effective effort is unverified. Max is a benchmark comparison only."),
]

# Hydrogen and Neon XHigh returned INVALID_ARGUMENT. Helium XHigh passed
# through the corrected standard endpoint and requires a separate host proof.
UNAVAILABLE_AGY = {
    "gemini/gemini-4-hydrogen": "gemini-4-hydrogen-xhigh",
    "gemini/gemini-4-neon": "gemini-4-neon-xhigh",
}
NEW_ALIASES = {"grok-4.7": "grok-4.6", "gpt-6-sol": "gpt-6-astra",
               "gemini-helium-xhigh": "gemini-4-hydrogen-high",
               **{f"gemini-helium-{e}": f"gemini-4-hydrogen-{e}" for e in ("high", "medium", "low")},
               "gpt-6-luna": "gpt-6-astra", "gpt-6.1-sol": "gpt-6-sol",
               "claude-sonnet-5-5": "claude-sonnet-5", "claude-haiku-5-5": "claude-sonnet-5-5",
               "claude-opus-5-6": "claude-opus-5", "claude-sonnet-5-6": "claude-sonnet-5-5",
               "gemini-4-argon-high": "gemini-3.8-flash-high",
               "gemini-4-argon-medium": "gemini-3.8-flash-medium",
               "gpt-5.4-mini": "gpt-5.4", "gpt-6.1-terra": "gpt-5.6-terra",
               "claude-fable-5-2": "claude-fable-5-1",
               **{f"gemini-4-carbon-{e}": f"gemini-3.8-flash-{e}" for e in ("high", "medium", "low")},
               **{f"gemini-4-hydrogen-{e}": "gemini-3.8-flash-" + e
                  for e in ("high", "medium", "low")},
               **{f"gemini-4-neon-{e}": "gemini-3.8-flash-" + e
                  for e in ("high", "medium", "low")},
               "gpt-6.3-astra": "gpt-6.2-astra",
               "gpt-6.2-astra": "gpt-6-astra", "gpt-6.2-sol": "gpt-6.1-sol",
               }  # catalog selector -> alias to clone
# AA labels every Fable 5.2 row "Default Fallback", but only the four
# below-max efforts of Opus and Sonnet 5.6. Key by AA slug, not family.
NEW_ROW_FALLBACKS = {
    "claude-fable-5-2": "default",
    **{f"{model}-{effort}": "default"
       for model in ("claude-fable-5-2", "claude-opus-5-6", "claude-sonnet-5-6")
       for effort in ("xhigh", "high", "medium", "low")},
}
# AA's family slug and agy's effort-encoded selector are different identities.
# A known selector is a probe target, never proof that this host can use it.
RUNTIME_SELECTORS = {"gemini-4-argon": "gemini-4-argon-high"}

# Operator-approved retirements, independent of whether AA still publishes a score.
# config id -> (retirement date, one-line reason)
# The 2026-10-02 gpt-5.4-mini retirement was reversed on 2026-10-18; see NEW_ROWS.
RETIRED_ROWS: dict[str, tuple[str, str]] = {}


def half_up(value: float) -> int:
    # round() is banker's rounding; a registry score must not depend on parity.
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def dump(value: dict) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def _read_path(record, path):
    for key in path:
        if not isinstance(record, dict):
            return None
        record = record.get(key)
    return record


# Only alternate representations of the same quantity belong here.
# A revised benchmark has its own KEEP field and reader, never an alias.
FIELD_ALIASES = {
    ("automationBenchPartialScore",): ("automationbenchPartialScore",),
    ("timeToFirstAnswerToken", "total"): ("headline", "timeToFirstAnswerToken"),
    ("outputSpeed",): ("headline", "outputSpeed"),
    ("omniscienceBreakdown", "hallucinationRate"): ("omniscienceHallucinationRate",),
    ("omniscienceBreakdown", "accuracy"): ("omniscienceAccuracy",),
}


def _measurement(record, path):
    value = _read_path(record, path)
    if value is None and path in FIELD_ALIASES:
        alternate = _read_path(record, FIELD_ALIASES[path])
        if type(alternate) in (float, int):
            return alternate
    return value


def _normalize(record):
    for path in FIELD_ALIASES:
        if _read_path(record, path) is not None:
            continue
        value = _measurement(record, path)
        if value is None:
            continue
        target = record
        if len(path) == 2:
            if record.get(path[0]) is None:
                record[path[0]] = {}
            target = record[path[0]]
        if isinstance(target, dict):
            target[path[-1]] = value


def parse_records(body: str) -> dict[str, dict]:
    """The page embeds every model as escaped JSON; take each object that carries a score."""
    text = body.replace('\\"', '"').replace("\\\\", "\\")
    records: dict[str, dict] = {}
    for match in re.finditer(r'"intelligenceIndex":', text):
        start, depth = match.start(), 0
        while start > 0:
            char = text[start]
            if char == "}":
                depth += 1
            elif char == "{":
                if depth == 0:
                    break
                depth -= 1
            start -= 1
        end, depth = match.start(), 0
        while end < len(text):
            char = text[end]
            if char == "{":
                depth += 1
            elif char == "}":
                if depth == 0:
                    break
                depth -= 1
            end += 1
        try:
            obj = json.loads(text[start:end + 1])
        except ValueError:
            continue
        slug = obj.get("slug")
        if not isinstance(slug, str):
            continue
        # A model appears several times, each copy carrying a different subset of
        # fields; which copy comes first varies between fetches.
        merged = records.setdefault(slug, {})
        for key, value in obj.items():
            if merged.get(key) is None:
                merged[key] = value
            elif key in ("headline", "timeToFirstAnswerToken", "omniscienceBreakdown"):
                if isinstance(value, dict) and isinstance(merged[key], dict):
                    for part, observation in value.items():
                        if merged[key].get(part) is None:
                            merged[key][part] = observation
    # Wait for all copies so a canonical zero always beats a fallback.
    for record in records.values():
        _normalize(record)
    return records


def cmd_fetch(args) -> int:
    url = PAGE.format(slug=args.slug)
    body = subprocess.run(["curl", "-sSL", "--fail", "-A", UA, "--max-time", "120", url],
                          check=True, capture_output=True, text=True).stdout
    version = re.search(r"Intelligence Index v([0-9.]+)", body)
    if not version:
        sys.exit("fetch: the page names no Intelligence Index version")
    records = parse_records(body)
    kept = {}
    for slug, obj in sorted(records.items()):
        if not VENDOR_SLUG.match(slug) or obj.get("intelligenceIndex") is None:
            continue
        row = {key: obj.get(key) for key in KEEP}
        effort = obj.get("effort")
        row["effort_label"] = effort.get("slug") if isinstance(effort, dict) else effort
        kept[slug] = row
    extract = {
        "source_url": url,
        "fetched_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "page_sha256": hashlib.sha256(body.encode()).hexdigest(),
        "benchmark_version": version.group(1),
        "records_on_page": len(records),
        "records": kept,
    }
    Path(args.out).write_bytes(dump(extract))
    print(f"fetch: AA v{extract['benchmark_version']}, {len(records)} records on page, "
          f"{len(kept)} vendor records kept -> {args.out}")
    return 0


MERGE_RULE = {
    "id": "own-page-then-latest-populated-v1",
    "description": (
        "For each field, prefer non-null observations; among them prefer the model's "
        "own page (exact URL slug), then the latest fetched_at instant. Break ties by "
        "source URL and page SHA256 in ascending order. Null-only fields stay null. "
        "Fetch time is an observation-time tie-break, not proof of AA revision age. "
        "Record every unequal observation, including null versus populated values."
    ),
}


def merge_extracts(paths: list[Path]) -> dict:
    """Merge offline captures, independent of argument order and local path names."""
    captures = {}
    version = None
    for path in paths:
        page = json.loads(path.read_text())
        if version is not None and page["benchmark_version"] != version:
            raise ValueError("merge: benchmark versions differ")
        version = page["benchmark_version"]
        stamp = datetime.fromisoformat(page["fetched_at"].replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError("merge: fetched_at must include a timezone")
        key = (page["source_url"], page["fetched_at"], page["page_sha256"])
        if key in captures and captures[key] != page:
            raise ValueError("merge: identical capture metadata has different records")
        captures[key] = page
    if not captures:
        raise ValueError("merge: no page extracts")
    pages = [captures[key] for key in sorted(captures)]
    sources = []
    observations = {}
    for number, page in enumerate(pages, 1):
        source_id = f"page-{number:03d}"
        sources.append({
            "id": source_id,
            **{key: page[key] for key in ("source_url", "fetched_at", "page_sha256", "records_on_page")},
            "vendor_records": len(page["records"]),
        })
        own_slug = urlparse(page["source_url"]).path.rstrip("/").rsplit("/", 1)[-1]
        instant = datetime.fromisoformat(page["fetched_at"].replace("Z", "+00:00")).timestamp()
        for slug, record in page["records"].items():
            observations.setdefault(slug, []).append((
                (own_slug != slug, -instant, page["source_url"], page["page_sha256"]), source_id, record))
    records, provenance, conflicts = {}, {}, []
    for slug, candidates in sorted(observations.items()):
        candidates.sort()
        records[slug] = {}
        provenance[slug] = {"preferred_page": candidates[0][1], "fields": {}}
        for field in sorted({key for _, _, record in candidates for key in record}):
            populated = [item for item in candidates if item[2].get(field) is not None]
            eligible = populated or [item for item in candidates if field in item[2]]
            _, selected, record = eligible[0]
            value = copy.deepcopy(record[field])
            records[slug][field] = value
            provenance[slug]["fields"][field] = selected
            variants = {}
            for _, source_id, observed in candidates:
                present = field in observed
                observed_value = observed.get(field)
                key = json.dumps([present, observed_value], sort_keys=True)
                variants.setdefault(key, {"present": present, "value": observed_value, "pages": []})["pages"].append(source_id)
            if len(variants) > 1:
                conflicts.append({"slug": slug, "field": field, "selected_page": selected,
                                  "selected_value": value, "rule": MERGE_RULE["id"],
                                  "observations": [variants[key] for key in sorted(variants)]})
    return {
        "benchmark_version": version,
        "fetched_at": max(datetime.fromisoformat(p["fetched_at"].replace("Z", "+00:00"))
                          for p in pages).astimezone(timezone.utc).isoformat(timespec="seconds"),
        "merge_rule": copy.deepcopy(MERGE_RULE), "sources": sources,
        "records": records, "record_sources": provenance, "conflicts": conflicts,
    }


def append_extract(base: dict, incoming: dict) -> dict:
    """同版加列：保留既有量測及來源，只納入新抽取中尚未存在的模型。"""
    if base["benchmark_version"] != incoming["benchmark_version"]:
        raise ValueError("merge: benchmark versions differ")
    result = copy.deepcopy(base)
    added = sorted(incoming["records"].keys() - base["records"].keys())
    # 來源編號重新配置，舊紀錄、衝突與回填證據原樣保留。
    used = {source["id"] for source in result["sources"]}
    remap = {}
    number = 1
    for source in incoming["sources"]:
        while f"page-{number:03d}" in used:
            number += 1
        sid = f"page-{number:03d}"
        used.add(sid)
        remap[source["id"]] = sid
        result["sources"].append(dict(source, id=sid))
    for slug in added:
        result["records"][slug] = copy.deepcopy(incoming["records"][slug])
        provenance = incoming["record_sources"][slug]
        result["record_sources"][slug] = {
            "preferred_page": remap[provenance["preferred_page"]],
            "fields": {field: remap[sid] for field, sid in provenance["fields"].items()},
        }
    for conflict in incoming["conflicts"]:
        if conflict["slug"] not in added:
            continue
        conflict = copy.deepcopy(conflict)
        conflict["selected_page"] = remap[conflict["selected_page"]]
        for observation in conflict["observations"]:
            observation["pages"] = [remap[sid] for sid in observation["pages"]]
        result["conflicts"].append(conflict)
    result["fetched_at"] = max(
        datetime.fromisoformat(item["fetched_at"].replace("Z", "+00:00"))
        for item in (base, incoming)).astimezone(timezone.utc).isoformat(timespec="seconds")
    result["append_rule"] = {
        "id": "preserve-base-add-new-slugs-v1",
        "base_sha256": hashlib.sha256(dump(base)).hexdigest(),
        "added_slugs": added,
        "preserved_slugs": sorted(incoming["records"].keys() & base["records"].keys()),
    }
    return result


def cmd_merge(args) -> int:
    try:
        merged = merge_extracts([Path(path) for path in args.inputs])
        if args.base:
            merged = append_extract(json.loads(Path(args.base).read_text()), merged)
            merged["append_rule"]["base_extract"] = args.base
    except (KeyError, ValueError) as exc:
        sys.exit(str(exc))
    Path(args.out).write_bytes(dump(merged))
    print(f"merge: {len(merged['sources'])} pages, {len(merged['records'])} vendor records, "
          f"{len(merged['conflicts'])} field conflicts -> {args.out}")
    return 0


def cmd_fill(args) -> int:
    """Give back a value AA published once and later withdrew, from an earlier capture.

    AA re-measures speed and sometimes blanks a figure for days; a withdrawn value keeps
    its earlier figure rather than dropping the row out of a lane. Every fill is listed
    in the extract so the evidence report can cite it.
    """
    extract = json.loads(Path(args.extract).read_text())
    earlier_doc = json.loads(Path(args.earlier).read_text())
    if earlier_doc.get("benchmark_version") != extract.get("benchmark_version"):
        sys.exit("fill: benchmark versions differ")
    earlier = earlier_doc["records"]
    filled = []
    for slug, record in extract["records"].items():
        for field, value in (earlier.get(slug) or {}).items():
            if value not in (None, {}, []) and record.get(field) in (None, {}, []):
                record[field] = copy.deepcopy(value)
                filled.append({"slug": slug, "field": field})
            elif isinstance(value, dict) and isinstance(record.get(field), dict):
                for subkey, subval in value.items():
                    if subval not in (None, {}, []) and record[field].get(subkey) in (None, {}, []):
                        record[field][subkey] = copy.deepcopy(subval)
                        filled.append({"slug": slug, "field": f"{field}.{subkey}"})
    extract["filled_from_earlier_capture"] = {
        "source": str(Path(args.earlier).resolve().relative_to(REPO)), "fields": filled}
    Path(args.out).write_bytes(dump(extract))
    print(f"fill: {len(filled)} field(s) from {args.earlier} -> {args.out}")
    for entry in filled:
        print(f"  {entry['slug']}: {entry['field']}")
    return 0


def rescore(row: dict, record: dict, version: str, as_of: str, report: str) -> None:
    row["score"] = half_up(record["intelligenceIndex"])
    row["score_raw"] = round(record["intelligenceIndex"], 2)
    row["estimated"] = bool(record["intelligenceIndexIsEstimated"])
    row["evidence_marker"] = "estimated" if row["estimated"] else "unmarked"
    row["benchmark_version"], row["as_of"], row["evidence_report"] = version, as_of, report


PROXY_MODEL = "gemini-pro-orchestrator-g1-pro"
PROXY_ID = "gemini/" + PROXY_MODEL
# Conservative target-only ceiling from the two scored Orchestrator families.
PROXY_OF = ("gemini/gemini-4-neon-high", "gemini/gemini-4-carbon")
EFFORT_ORDER = {effort: rank for rank, effort in enumerate(("low", "medium", "high", "xhigh", "max"))}

MYTHOS_MODEL = "claude-mythos-5-2"
MYTHOS_DOC = "https://platform.claude.com/docs/en/models/mythos-5-2/overview"
MYTHOS_REPORT = "docs/reports/claude-mythos-5-2-scores.md"


def mythos_rows(scored: list[dict], records: dict, version: str, as_of: str, report: str) -> list[dict]:
    """Prefer an exact AA observation, then the approved same-effort Fable score."""
    sources = {r["effort"]: r for r in scored if r["vendor"] == "claude" and r["model"] == "claude-fable-5-2"
               and r["reasoning"] == "adaptive" and r["fallback"] == "default"
               and not r["estimated"] and not r.get("score_source")}
    rows = []
    for effort in ("max", "xhigh", "high", "medium", "low"):
        slug = MYTHOS_MODEL + ("" if effort == "max" else "-" + effort)
        cid = "claude/" + slug
        record = records.get(slug)
        if record is not None and not record["intelligenceIndexIsEstimated"]:
            row = dict(id=cid, vendor="claude", model=MYTHOS_MODEL, effort=effort, reasoning="adaptive",
                       fallback="default", aa_slug=slug, source_urls=[PAGE.format(slug=slug)])
            rescore(row, record, version, as_of, report)
        elif effort in sources:
            source = sources[effort]
            row = dict(source, id=cid, model=MYTHOS_MODEL, aa_slug=None, estimated=True, evidence_marker="estimated",
                       score_source="vendor-equivalent", proxy_of=[source["id"]], authority_eligible=True,
                       evidence_report=MYTHOS_REPORT, source_urls=[MYTHOS_DOC, *source["source_urls"]],
                       reason=("Anthropic documents the same specifications and pricing as Fable 5.2 "
                               "for verified organizations. The score uses Fable at matching effort."))
        else:
            continue
        row["transport_mapping"] = {"status": "unknown", "runtime_verified": False,
                                    "candidate_model_ids": [MYTHOS_MODEL]}
        rows.append(row)
    return rows


def derive_scores(scored: list[dict], unknown: list[dict],
                  comparison: list[dict] | None = None) -> tuple[list[dict], list[dict]]:
    """Use measured dispatch rows for bounds and measured comparison rows for the proxy."""
    measured = {row["id"]: row for row in scored}
    proxy_sources = {row["id"]: row for row in (comparison or [])}
    proxy_sources.update(measured)
    missing = set(PROXY_OF) - proxy_sources.keys()
    if missing:
        sys.exit(f"build: missing proxy sources: {', '.join(sorted(missing))}")
    sources = [proxy_sources[cid] for cid in PROXY_OF]
    proxy = copy.deepcopy(sources[0])
    proxy.update(id=PROXY_ID, model=PROXY_MODEL, effort=None, aa_slug=None,
                 score_source="proxy", proxy_of=list(PROXY_OF),
                 score=max(r["score"] for r in sources), score_raw=max(r["score_raw"] for r in sources),
                 estimated=True, authority_eligible=False,
                 score_formula="max(" + ", ".join(PROXY_OF) + ")",
                 reason="Proxy score, not AA measured; strongest internal model for this selector",
                 source_urls=sorted({url for r in sources for url in r["source_urls"]}),
                 transport_mapping={"status": "unknown", "runtime_verified": False,
                                    "candidate_model_ids": [PROXY_MODEL]})
    scored.append(proxy)
    remaining = []
    for row in unknown:
        rank = EFFORT_ORDER.get(row["effort"])
        higher = [r for r in measured.values()
                  if (r["vendor"], r["model"]) == (row["vendor"], row["model"])
                  and rank is not None and EFFORT_ORDER.get(r["effort"], -1) > rank]
        if not higher or "operator-approved retirement" in row.get("reason", ""):
            remaining.append(row)
            continue
        source = min(higher, key=lambda r: (r["score"], r["score_raw"], r["id"]))
        bounded = copy.deepcopy(row)
        selector = f"{row['model']}-{row['effort']}" if row["vendor"] == "gemini" else row["model"]
        bounded.update(score=source["score"], score_raw=source["score_raw"], estimated=True,
                       status="bounded", aa_slug=None, score_source="upper-bound", bound_from=source["id"],
                       authority_eligible=False, source_urls=source["source_urls"],
                       reason="Upper bound, not measured quality: lower effort cannot exceed higher effort",
                       transport_mapping={"status": "unknown", "runtime_verified": False,
                                          "candidate_model_ids": [selector]})
        scored.append(bounded)
    return scored, remaining


def cmd_build(args) -> int:
    output = getattr(args, "out", None)
    domain_strength = getattr(args, "domain_strength", None)
    if domain_strength is not None and output is None:
        sys.exit("build: --domain-strength requires a new --out path")
    overlap = set(RETIRED_ROWS) & {row[0] for row in NEW_ROWS}
    if overlap:
        sys.exit(f"build: retired rows cannot also be in NEW_ROWS: {', '.join(sorted(overlap))}")
    extract = json.loads(Path(args.extract).read_text())
    records, version, as_of = extract["records"], extract["benchmark_version"], args.as_of
    old = json.loads(Path(args.base).read_text())
    # Rebuild derived rows from source data on every run; never carry a stale bound.
    old = copy.deepcopy(old)
    for row in old["scored_configs"]:
        if row.get("score_source") == "upper-bound":
            restored = copy.deepcopy(row)
            for key in ("score_source", "bound_from", "score_raw", "aa_slug"):
                restored.pop(key, None)
            restored.update(score=None, estimated=None, status="unknown")
            old["unknown_configs"].append(restored)
    # Re-evaluate Mythos each time: a previously measured score may become estimated or disappear.
    old["scored_configs"] = [r for r in old["scored_configs"] if not r.get("score_source")
                             and (r["vendor"], r["model"]) != ("claude", MYTHOS_MODEL)]
    new = copy.deepcopy(old)
    # a second snapshot on the same day must not reuse the first one's id or overwrite its reports
    tag = as_of if args.revision == 1 else f"{as_of}-v{args.revision}"
    report = lambda vendor: f"docs/reports/aa-{vendor}-evidence-{tag}.md"  # noqa: E731

    # fetch keeps only scored records, so a scoreless model shows up only as its own captured page.
    pages = {urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]
             for url in [page["source_url"] for page in extract.get("sources", [])]
             + ([extract["source_url"]] if "source_url" in extract else [])}
    unseen = sorted(row["id"] for row in old["scored_configs"]
                    if row["id"] not in RETIRED_ROWS
                    and row["aa_slug"] not in records and row["aa_slug"] not in pages)
    if unseen:
        sys.exit("build: the extract neither scores nor captured the page of these base rows "
                 f"(fetch their pages or retire them): {', '.join(unseen)}")

    scored, dropped = [], []
    for row in new["scored_configs"]:
        record = records.get(row["aa_slug"])
        if row["id"] in RETIRED_ROWS or record is None:
            dropped.append(row)
            continue
        rescore(row, record, version, as_of, report(row["vendor"]))
        scored.append(row)
    by_id = {row["id"]: row for row in old["scored_configs"]}

    def shape_of(cid: str, vendor: str, shape: str) -> dict:
        if shape in by_id:
            return by_id[shape]
        # The named sibling lost its score; any scored row of the vendor has the same transport shape.
        sibling = next((row for row in old["scored_configs"]
                        if row["vendor"] == vendor and row["model"] not in RUNTIME_SELECTORS), None)
        if sibling is None:
            sys.exit(f"build: {cid} copies {shape}, which the base does not score, "
                     f"and the base scores no other {vendor} row")
        return sibling
    already_unknown = {(row["vendor"], row["model"], row["effort"], row["reasoning"])
                       for row in old["unknown_configs"]}
    withdrawn: set[tuple] = set()
    for cid, vendor, model, effort, reasoning, slug, shape in NEW_ROWS:
        if cid in {row["id"] for row in scored}:
            continue
        if cid in {row["id"] for row in dropped} or (
                (vendor, model, effort, reasoning) in already_unknown and slug not in records):
            # AA withdrew a row an earlier snapshot added: it stays in unknown_configs, unscored.
            withdrawn.add((vendor, model, effort, reasoning))
            continue
        if slug not in records:
            sys.exit(f"build: {slug} is not in the extract")
        row = copy.deepcopy(shape_of(cid, vendor, shape))
        row.update(id=cid, vendor=vendor, model=model, effort=effort, reasoning=reasoning,
                   fallback=NEW_ROW_FALLBACKS.get(slug), aa_slug=slug, source_urls=[PAGE.format(slug=slug)])
        # gemini selectors carry the effort in the model id, as target_row reads them
        row["transport_mapping"]["candidate_model_ids"] = [f"{model}-{effort}" if vendor == "gemini" else model]
        rescore(row, records[slug], version, as_of, report(vendor))
        scored.append(row)
    for row in scored:
        if row.get("aa_slug") in RUNTIME_SELECTORS:
            row["transport_mapping"] = {
                "status": "unknown",
                "candidate_model_ids": [RUNTIME_SELECTORS[row["aa_slug"]]],
                "runtime_verified": False,
                "reason": "Known agy selector; successful host transport probe and model access are still required",
            }
    scored.sort(key=lambda row: (-row["score"], -row["score_raw"], row["id"]))
    new["scored_configs"] = scored

    added = {(v, m, e, r) for _, v, m, e, r, _, _ in NEW_ROWS} - withdrawn
    unknown = [row for row in new["unknown_configs"]
               if (row["vendor"], row["model"], row["effort"], row["reasoning"]) not in added]
    for row in unknown:
        row["benchmark_version"], row["as_of"] = version, as_of
        row["evidence_report"] = report(row["vendor"])
    for row in dropped:
        retirement = RETIRED_ROWS.get(row["id"])
        reason = (f"Omnilane operator-approved retirement {retirement[0]}: {retirement[1]}; "
                  "AA still lists the model; earlier score is not carried over" if retirement else
                  f"AA v{version} no longer lists {row['aa_slug']}; the earlier score is not carried over")
        unknown.append({
            "id": "/".join(str(row[key]) for key in ("vendor", "model", "effort", "reasoning")).replace("None", "none"),
            **{key: row[key] for key in ("vendor", "model", "effort", "reasoning", "fallback")},
            "score": None, "estimated": None, "benchmark_version": version, "as_of": as_of,
            "status": "unknown", "authority_eligible": False,
            "reason": reason,
            "source_urls": [], "evidence_report": report(row["vendor"]), "mapping_status": "unknown",
            "transport_mapping": {"status": "unknown", "runtime_verified": False, "resolved_config_id": None},
        })
    # Seed known scoreless selectors; derive_scores may assign conservative bounds.
    for effort in ("medium", "low"):
        cid = f"gemini/gemini-4-argon/{effort}/unspecified"
        if ("gemini", "gemini-4-argon", effort, "unspecified") not in added \
                and not any(row["id"] == cid for row in unknown):
            unknown.append({
                "id": cid, "vendor": "gemini", "model": "gemini-4-argon",
                "effort": effort, "reasoning": "unspecified", "fallback": None,
                "score": None, "estimated": None, "benchmark_version": version,
                "as_of": as_of, "status": "unknown", "authority_eligible": False,
                "reason": "Known agy selector; no separate AA score; do not reuse High score",
                "source_urls": [], "evidence_report": report("gemini"),
                "mapping_status": "unknown",
                "transport_mapping": {"status": "unknown", "runtime_verified": False,
                                      "resolved_config_id": None},
            })
    comparison_sources = []
    for row in new.get("reference_configs", []):
        if row["id"] not in PROXY_OF:
            continue
        record = records.get(row.get("aa_slug"))
        if record is None:
            continue
        source = copy.deepcopy(row)
        rescore(source, record, version, as_of, report(source["vendor"]))
        comparison_sources.append(source)
    mythos = mythos_rows(scored, records, version, as_of, report("claude"))
    covered = {r["effort"] for r in mythos}
    unknown = [r for r in unknown if not (r["vendor"] == "claude" and r["model"] == MYTHOS_MODEL
                                          and r["reasoning"] == "adaptive" and r["fallback"] == "default"
                                          and r["effort"] in covered)]
    scored, unknown = derive_scores(scored, unknown, comparison_sources)
    scored.extend(mythos)
    unavailable = [row for row in scored if row["id"] in UNAVAILABLE_AGY]
    scored = [row for row in scored if row["id"] not in UNAVAILABLE_AGY]
    scored.sort(key=lambda row: (-row["score"], -row["score_raw"], row["id"]))
    new["scored_configs"] = scored
    new["unknown_configs"] = unknown

    # A reference row that NEW_ROWS now scores is no longer comparison-only.
    new["reference_configs"] = [row for row in new["reference_configs"]
                                if row["id"] not in {r[0] for r in NEW_ROWS} and row["aa_slug"] in records]
    for row in new["reference_configs"]:
        if row["aa_slug"] in records:
            rescore(row, records[row["aa_slug"]], version, as_of, report(row["vendor"]))
    have_reference = {row["id"] for row in new["reference_configs"]}
    for cid, vendor, model, effort, reasoning, slug, reason in REFERENCE_ROWS:
        if cid in have_reference:
            continue
        if slug not in records:
            # Reference-only entries never inherit a score from an older benchmark.
            continue
        if not old["reference_configs"]:
            sys.exit(f"build: {cid} needs a reference row in the base to copy its shape")
        row = copy.deepcopy(old["reference_configs"][0])
        row.update(id=cid, vendor=vendor, model=model, effort=effort, reasoning=reasoning,
                   fallback=None, aa_slug=slug, source_urls=[PAGE.format(slug=slug)],
                   authority_eligible=False, reference_reason=reason)
        row.pop("unavailable_selector", None)
        row["transport_mapping"] = {"status": "unknown", "runtime_verified": False, "candidate_model_ids": []}
        rescore(row, records[slug], version, as_of, report(vendor))
        new["reference_configs"].append(row)

    for row in unavailable:
        selector = UNAVAILABLE_AGY[row["id"]]
        row.update(authority_eligible=False, unavailable_selector=selector,
                   reference_reason="agy rejected XHigh; retained as an AA comparison only")
        row["transport_mapping"]["candidate_model_ids"] = []
        new["reference_configs"].append(row)
    new["aliases"] = [alias for alias in new["aliases"]
                      if alias["catalog_model"] not in UNAVAILABLE_AGY.values()]
    live_ids = {row["id"] for row in scored}
    # An alias made entirely of retired rows also leaves the configure catalog.
    new["aliases"] = [alias for alias in new["aliases"]
                      if not (alias["candidate_config_ids"] and
                              set(alias["candidate_config_ids"]) <= RETIRED_ROWS.keys())]
    for alias in new["aliases"]:
        alias["candidate_config_ids"] = [cid for cid in alias["candidate_config_ids"] if cid in live_ids]
        for cid, vendor, model, *_ in NEW_ROWS:
            if (alias["catalog_vendor"], alias["catalog_model"]) == (vendor, model) \
                    and cid in live_ids and cid not in alias["candidate_config_ids"]:
                alias["candidate_config_ids"].append(cid)
    # Replace the earlier AA-only family alias with the known configure selector.
    new["aliases"] = [a for a in new["aliases"] if a["catalog_model"] not in RUNTIME_SELECTORS]
    # Runtime aliases mirror configure.sh, without inheriting transport proof.
    have = {(alias["catalog_vendor"], alias["catalog_model"]) for alias in new["aliases"]}
    for model, source in NEW_ALIASES.items():
        template = next(a for a in new["aliases"] if a["catalog_model"] == source)
        if (template["catalog_vendor"], model) not in have:
            clone = copy.deepcopy(template)
            clone["catalog_model"] = model
            # a gemini selector carries the effort (gemini-4-carbon-medium), as target_row reads it
            clone["candidate_config_ids"] = [cid for cid, v, m, e, _, slug, _ in NEW_ROWS
                                             if cid in live_ids and (RUNTIME_SELECTORS.get(slug, m) == model
                                             or (v == "gemini" and f"{m}-{e}" == model))]
            new["aliases"].insert(new["aliases"].index(template), clone)

    # A family alias lists candidates only. Never copy Fable's transport identity.
    new["aliases"] = [a for a in new["aliases"] if a["catalog_model"] != MYTHOS_MODEL]
    mythos_ids = [r["id"] for r in scored if r["vendor"] == "claude" and r["model"] == MYTHOS_MODEL]
    if mythos_ids:
        template = next(a for a in new["aliases"] if a["catalog_model"] == "claude-fable-5-2")
        new["aliases"].append(dict(template, catalog_model=MYTHOS_MODEL, candidate_config_ids=mythos_ids))

    vendors: dict[str, int] = {}
    for row in scored:
        vendors[row["vendor"]] = vendors.get(row["vendor"], 0) + 1
    new["coverage"] = {"scored_configs": len(scored), "reference_configs": len(new["reference_configs"]),
                       "unknown_configs": len(unknown), "aliases": len(new["aliases"]),
                       "by_vendor": {v: vendors.get(v, 0) for v in old["coverage"]["by_vendor"]}}
    source = {"extract": str(Path(args.extract).resolve().relative_to(REPO)),
              "fetched_at": extract["fetched_at"]}
    if "sources" in extract:
        source.update(extract_sha256=hashlib.sha256(Path(args.extract).read_bytes()).hexdigest(),
                      pages=extract["sources"], merge_rule=extract["merge_rule"])
    else:
        source.update(page_url=extract["source_url"], page_sha256=extract["page_sha256"])
    approval = {"status": args.approval, "scope": f"aa-v{version}-rebaseline",
                "source": f"docs/reports/aa-rebaseline-{tag}.md",
                "estimated_scores": "approved_provisional" if args.approval == "approved"
                else "provisional_pending_review"}
    approval_basis = getattr(args, "approval_basis", None)
    if approval_basis:
        if args.approval != "approved":
            sys.exit("build: --approval-basis requires --approval approved")
        approval["basis"] = approval_basis
    new["snapshot"].update(
        id=f"aa-v{version}-{as_of}-v{args.revision}", benchmark_version=version, as_of=as_of,
        source=source, approval=approval)
    new.setdefault("schema_notes", {})["score_rounding"] = (
        "For an AA measurement, score is the full-precision index rounded half-up to an integer; "
        "score_raw displays the index to two decimals. Derived scores follow their specified source.")
    # A rebuilt snapshot cannot inherit a pointer bound to the previous payload.
    new["snapshot"].pop("domain_strength", None)
    if domain_strength is not None:
        if __package__:
            from .aa_domain_projection import companion_path, load_companion
            from .lib import aa_domain_metadata
        else:
            from aa_domain_projection import companion_path, load_companion
            from lib import aa_domain_metadata

        try:
            companion = companion_path(domain_strength, "companion.path")
            _, digest = load_companion(companion, new)
            pointer = {"path": companion.relative_to(REPO).as_posix(),
                       "schema_version": aa_domain_metadata.SCHEMA_VERSION, "sha256": digest}
            aa_domain_metadata.validate_pointer(pointer)
        except ValueError as exc:
            sys.exit(f"build: {exc}")
        new["snapshot"]["domain_strength"] = pointer
    if output is None:
        output = REGISTRY
        output.write_bytes(dump(new))
    else:
        try:
            # Publish complete bytes without replacing an existing output, even on retry.
            with tempfile.TemporaryDirectory(prefix=".aa-candidate-", dir=output.parent) as directory:
                complete = Path(directory) / "registry.json"
                complete.write_bytes(dump(new))
                os.link(complete, output)
        except OSError as exc:
            sys.exit(f"build: --out: {exc}")
    print(f"build: {len(scored)} scored ({sum(r['estimated'] for r in scored)} estimated), "
          f"{len(unknown)} unknown, dropped {[r['id'] for r in dropped]}")
    print(f"build: sha256 {hashlib.sha256(output.read_bytes()).hexdigest()}")
    return 0


def cmd_report(args) -> int:
    old = {row["id"]: row for row in json.loads(Path(args.old).read_text())["scored_configs"]}
    new = json.loads(REGISTRY.read_text())
    as_of, version = new["snapshot"]["as_of"], new["snapshot"]["benchmark_version"]
    out = REPO / "docs/reports"
    out.mkdir(parents=True, exist_ok=True)
    vendors = sorted(set(new["coverage"]["by_vendor"]) | {r["vendor"] for r in new["reference_configs"]})
    for vendor in vendors:
        lines = [f"# AA v{version} evidence: {vendor} ({as_of})", "",
                 f"Generated by `scripts/aa_rebaseline.py report` from `{new['snapshot']['source']['extract']}` "
                 f"(source sha256 `{new['snapshot']['source'].get('extract_sha256', new['snapshot']['source'].get('page_sha256'))[:16]}…`).", ""]
        approval = new["snapshot"].get("approval", {})
        if approval.get("basis"):
            lines += [f"Operator approval ({approval.get('status', 'unknown')}): {approval['basis']}", ""]
        lines += ["| config | effort | raw | score | estimated | previous | source |", "|---|---|---|---|---|---|---|"]
        for row in new["scored_configs"]:
            if row["vendor"] != vendor:
                continue
            before = old.get(row["id"])
            lines.append(f"| {row['id']} | {row['effort']} | {row['score_raw']} | {row['score']} | "
                         f"{'yes' if row['estimated'] else 'no'} | "
                         f"{before['score'] if before else 'new'} | "
                         f"{row.get('score_source', 'AA measured')}: "
                         f"{row.get('bound_from', row.get('proxy_of', row['source_urls'][0]))} |")
        refs = [r for r in new["reference_configs"] if r["vendor"] == vendor]
        if refs:
            lines += ["", "## Comparison only", "",
                      "| config | effort | raw | score | reason | source |", "|---|---|---|---|---|---|"]
            for row in refs:
                lines.append(f"| {row['id']} | {row['effort']} | {row['score_raw']} | {row['score']} | "
                             f"{row['reference_reason']} | {row['source_urls'][0]} |")
        new_identities = {(r["vendor"], r["model"], r["effort"], r["reasoning"]) for r in new["scored_configs"]}
        gone = [cid for cid, row in old.items() if row["vendor"] == vendor
                and cid not in {r["id"] for r in new["scored_configs"]}
                and (row["vendor"], row["model"], row["effort"], row["reasoning"]) not in new_identities]
        retired = [cid for cid in gone if cid in RETIRED_ROWS]
        unavailable = [cid for cid in gone if cid in UNAVAILABLE_AGY]
        if unavailable:
            lines += ["", "Provider rejected XHigh; retained in reference_configs: " + ", ".join(unavailable)]
        withdrawn = [cid for cid in gone if cid not in RETIRED_ROWS and cid not in UNAVAILABLE_AGY]
        if withdrawn:
            lines += ["", "No current AA index. Moved to unknown_configs for " + ", ".join(withdrawn)]
        if retired:
            lines += ["", "Retired by omnilane while still listed by AA, moved to unknown_configs:"]
            lines += [f"- {cid} ({RETIRED_ROWS[cid][0]}): {RETIRED_ROWS[cid][1]}" for cid in retired]
        # write where the rows point, so a same-day second snapshot never overwrites the first's report
        target = next((REPO / r["evidence_report"] for r in new["scored_configs"] + refs if r["vendor"] == vendor),
                      out / f"aa-{vendor}-evidence-{as_of}.md")
        target.write_text("\n".join(lines) + "\n")
    print(f"report: wrote {len(vendors)} vendor reports under {out}")
    return 0


def lane_table(path: Path) -> dict[str, list[tuple[str, str, str | None]]]:
    table = {}
    for line in path.read_text().splitlines():
        match = re.match(r"^([a-z][a-z-]*):\s*(.+)$", line.split("#")[0].rstrip())
        if not match or match.group(2).split()[0] in ("off", "vote"):
            continue
        chain = []
        for segment in match.group(2).split("|"):
            parts = segment.split()
            if len(parts) >= 2:
                chain.append((parts[0], parts[1], parts[2] if len(parts) > 2 and parts[2] != "-" else None))
        table[match.group(1)] = chain
    return table


def target_row(rows: list[dict], vendor: str, model: str, effort: str | None) -> dict | None:
    hits = [row for row in rows if row["vendor"] == vendor and row["reasoning"] != "non-reasoning"
            and (f"{row['model']}-{row['effort']}" == model if vendor == "gemini"
                 else row["model"] == model and row["effort"] == effort)]
    return hits[0] if len(hits) == 1 else None


def cmd_matrix(args) -> int:
    """Score-only view: it ignores transport verification, which is per host."""
    rows = json.loads(Path(args.registry).read_text())["scored_configs"]
    by_id = {row["id"]: row for row in rows}
    table = lane_table(Path(args.routing))
    print("| controller (ceiling) | " + " | ".join(table) + " |")
    print("|---|" + "---|" * len(table))
    for cid in args.controller:
        ceiling = by_id[cid]["score"]
        cells = []
        for chain in table.values():
            cell = "none"
            for index, (vendor, model, effort) in enumerate(chain):
                row = target_row(rows, vendor, model, effort)
                if row and row["score"] <= ceiling:
                    cell = f"{row['id'].split('/')[1]} {row['score']}" + (f" (#{index + 1})" if index else "")
                    break
            cells.append(cell)
        print(f"| {cid.split('/')[1]} ({ceiling}) | " + " | ".join(cells) + " |")
    return 0


def _nested(*path):
    def read(record):
        return _measurement(record, path)
    return read


MEASURES = {  # column title -> (reader, decimals, scale)
    "index": (_nested("intelligenceIndex"), 1, 1),
    "Terminal-Bench 4.0": (_nested("terminalBench40"), 3, 1),
    "Terminal-Bench 4.1": (_nested("terminalBench41"), 3, 1),
    "Terminal-Bench Science": (_nested("terminalBenchScience"), 3, 1),
    "FrontierCode-AA 2.0": (_nested("frontiercode20"), 3, 1),
    "HLE Diamond": (_nested("hleDiamond"), 3, 1),
    "CritPt Agentic Hard": (_nested("critptAgenticHard"), 3, 1),
    "GDP PDF All Pass": (_nested("gdpPdfAllPass"), 3, 1),
    "Omniscience accuracy": (_nested("omniscienceBreakdown", "accuracy"), 3, 1),
    "output speed (tok/s)": (_nested("outputSpeed"), 0, 1),
    "cache hit price ($/1M)": (_nested("cacheHitPrice"), 3, 1),
    "Terminal-Bench 2.1": (_nested("terminalBench21"), 3, 1),
    "SciCode": (_nested("scicode"), 3, 1),
    "hallucination rate": (_nested("omniscienceBreakdown", "hallucinationRate"), 3, 1),
    "knowledge (omniscience)": (_nested("omniscience"), 1, 1),
    "HLE": (_nested("hle"), 3, 1),
    "GPQA": (_nested("gpqa"), 3, 1),
    "CritPt": (_nested("critpt"), 3, 1),
    "Briefcase analytical Elo": (_nested("briefcaseBreakdown", "analyticalQuality", "elo"), 0, 1),
    "Briefcase overall Elo": (_nested("briefcaseBreakdown", "overall", "elo"), 0, 1),
    "Briefcase presentation Elo": (_nested("briefcaseBreakdown", "presentation", "elo"), 0, 1),
    "GDPval": (_nested("gdpvalNormalized"), 3, 1),
    "AutomationBench": (_nested("automationBenchPartialScore"), 3, 1),
    "MMMU-Pro": (_nested("mmmuPro"), 3, 1),
    "mlcrOverall": (_nested("mlcrOverall"), 3, 1),
    "AA-LCR": (_nested("lcr"), 3, 1),
    "minutes / task": (_nested("intelligenceIndexTimePerTask"), 1, 1 / 60),
    "first answer token (s)": (_nested("timeToFirstAnswerToken", "total"), 0, 1),
    "index run cost ($)": (_nested("intelligenceIndexCost", "total"), 0, 1),
}
LANE_MEASURES = {
    "hardest-coding": ("Terminal-Bench 4.0", "SciCode", "hallucination rate", "index run cost ($)"),
    "bulk-mechanical": ("Terminal-Bench 4.0", "minutes / task", "index run cost ($)"),
    "triage": ("index", "index run cost ($)", "minutes / task"),
    "hard-judgment": ("HLE", "Briefcase analytical Elo", "CritPt", "hallucination rate", "index run cost ($)"),
    "taste-final": ("Briefcase overall Elo", "Briefcase presentation Elo", "GDPval", "index run cost ($)"),
    "consult": ("index", "index run cost ($)"),
    "ui-draft": ("MMMU-Pro", "Terminal-Bench 4.0", "index run cost ($)"),
    "long-context": ("mlcrOverall", "AA-LCR", "index run cost ($)"),
    "fast-agentic": ("AutomationBench", "minutes / task", "first answer token (s)", "index run cost ($)"),
    "live-search": ("knowledge (omniscience)", "hallucination rate", "index run cost ($)"),
    "coding-overflow": ("Terminal-Bench 4.0", "SciCode", "index run cost ($)"),
}
# Value-first ordering (the `value` command): lane -> (measure, near-tie band, second measure,
# how much worse a cheaper row may be on it, lowest ceiling to compute). Strict lanes trade
# quality for money only on a near-tie; the others also count a row as close when it costs at
# most half as much for a gap up to twice the band.
VALUE_LANES = {
    "hardest-coding": ("Terminal-Bench 4.0", 0.02, "SciCode", 0.05, 40),
    "bulk-mechanical": ("Terminal-Bench 4.0", 0.06, "minutes / task", 2.0, 38),
    "hard-judgment": ("HLE", 0.02, "Briefcase analytical Elo", 150, 40),
    "taste-final": ("Briefcase overall Elo", 30, "Briefcase presentation Elo", 100, 40),
    "ui-draft": ("MMMU-Pro", 0.01, "Terminal-Bench 4.0", 0.05, 40),
    "fast-agentic": ("AutomationBench", 0.03, "minutes / task", 1.0, 38),
    "long-context": ("mlcrOverall", 0.02, None, None, 30),
}
# A tool loop waits for every first token, so a slow starter is no fast row whatever it scores.
VALUE_CAPS = {"fast-agentic": ("first answer token (s)", 10)}
STRICT_LANES = {"hardest-coding", "hard-judgment", "taste-final", "long-context", "coding-overflow"}
# AA v5.1 families with a measured below-max reasoning configuration.
VALUE_FAMILIES = {"claude-opus-5-6", "claude-sonnet-5-6",
                  "claude-opus-5-5", "claude-fable-5-2", "claude-sonnet-5-5",
                  "claude-haiku-5-5", "gpt-6.3-astra", "gpt-6.2-sol", "gpt-6.1-terra", "gpt-6-luna",
                  "grok-4.7", "gemini-4-carbon", "gemini-4-hydrogen", "gemini-4-neon", "gemini-helium"}
LOWER_IS_BETTER = {"minutes / task", "first answer token (s)", "hallucination rate"}


def value_pool(rows: list[dict]) -> list[dict]:
    """Rows the value rule may pick: reasoning rows below max of the routed families.

    A Gemini row keeps its effort in its own field like every other vendor's, so the
    family is the model as written; only the routing selector encodes it in the id.
    """
    return [r for r in rows if r["reasoning"] != "non-reasoning" and r["effort"] != "max"
            and r["model"] in VALUE_FAMILIES and not r.get("score_source")]


def value_picks(lane: str, pool: list[dict], records: dict, max_score: int) -> tuple[list[dict], object]:
    """The value rule for one lane over a given pool.

    Returns the chain of picks (highest caller ceiling first) and the per-ceiling pick
    function. `cmd_value` runs it on the whole routed pool; `omnilane subscription plan`
    runs it on the rows a user's subscriptions can call.
    """
    title, band, second, band2, floor = VALUE_LANES[lane]
    cost_of = MEASURES["index run cost ($)"][0]

    def measure(title, row):
        reader, _, scale = MEASURES[title]
        value = reader(records.get(row["aa_slug"]))
        return None if value is None else value * scale

    def pick(ceiling):
        reach = [r for r in pool if r["score"] <= ceiling and measure(title, r) is not None
                 and cost_of(records.get(r["aa_slug"])) is not None]
        if lane in VALUE_CAPS:
            cap_title, cap = VALUE_CAPS[lane]
            reach = [r for r in reach if measure(cap_title, r) is not None and measure(cap_title, r) <= cap]
        if not reach:
            return None
        cost = lambda r: cost_of(records.get(r["aa_slug"]))  # noqa: E731
        best = max(reach, key=lambda r: (measure(title, r), -cost(r)))
        near = []
        for r in reach:
            gap = measure(title, best) - measure(title, r)
            wide = lane not in STRICT_LANES and gap <= 2 * band and cost(r) <= 0.5 * cost(best)
            if not (gap <= band or wide):
                continue
            if second and measure(second, best) is not None:
                if measure(second, r) is None:
                    continue
                worse = measure(second, r) - measure(second, best)
                if (worse if second in LOWER_IS_BETTER else -worse) > band2:
                    continue
            near.append(r)
        return min(near, key=lambda r: (cost(r), -measure(title, r)))

    picks = []
    for ceiling in range(max_score, floor - 1, -1):
        chosen = pick(ceiling)
        if chosen and chosen not in picks:
            picks.append(chosen)
    return picks, pick


def cmd_value(args) -> int:
    """Per lane, the value pick for every caller ceiling and the chain those picks make."""
    records = json.loads(Path(args.extract).read_text())["records"]
    rows = json.loads(Path(args.registry).read_text())["scored_configs"]
    pool = value_pool(rows)
    max_score = max(r["score"] for r in rows)
    for lane, (title, band, second, band2, floor) in VALUE_LANES.items():
        picks, pick = value_picks(lane, pool, records, max_score)
        ceilings = range(max_score, floor - 1, -1)
        print(f"\n**{lane}** — {title}, band {band}" + (f"; {second} within {band2}" if second else "")
              + ("; near-ties only" if lane in STRICT_LANES else "; wide band") + "\n")
        for r in picks:
            print(f"- {r['vendor']} {r['model']} {r['effort']} (score {r['score']})")
        for ceiling in ceilings:
            want, got = pick(ceiling), next((r for r in picks if r["score"] <= ceiling), None)
            if want is not got:
                print(f"- ceiling {ceiling}: the chain gives {got and got['id']}, the rule prefers {want and want['id']}")
    return 0


def cmd_lanes(args) -> int:
    """Per lane, every candidate with the measurements that lane is ordered on."""
    records = json.loads(Path(args.extract).read_text())["records"]
    rows = json.loads(Path(args.registry).read_text())["scored_configs"]
    for lane, chain in lane_table(Path(args.routing)).items():
        titles = LANE_MEASURES.get(lane, ("index",))
        print(f"\n**{lane}**\n\n| # | candidate | score | " + " | ".join(titles) + " |")
        print("|---|---|---|" + "---|" * len(titles))
        for index, (vendor, model, effort) in enumerate(chain, 1):
            row = target_row(rows, vendor, model, effort)
            name = f"{vendor} {model}" + (f" {effort}" if effort else "")
            if row is None:
                print(f"| {index} | {name} | not scored | " + " | ".join("—" for _ in titles) + " |")
                continue
            cells = []
            for title in titles:
                reader, places, scale = MEASURES[title]
                value = reader(records.get(row["aa_slug"]))
                cells.append("not published" if value is None else f"{value * scale:.{places}f}")
            print(f"| {index} | {name} | {row['score']} | " + " | ".join(cells) + " |")
    return 0


COMPAT_ARCHIVE = REPO / "config/transport-compatibility.json"


def compat_entry(registry_bytes: bytes) -> dict:
    """The archive entry for one registry, built only from transport_compat's contract functions.

    selector_contract reads build_overlay.PROVEN, so an old entry reproduces only against the
    PROVEN of the commit that last wrote it; a row with no probe evidence is recorded as null.
    """
    sys.path.insert(0, str(REPO / "scripts/lib"))
    import transport_compat

    rows = json.loads(registry_bytes)["scored_configs"]
    return {"engine": transport_compat.engine_contract(),
            "registry_sha256": hashlib.sha256(registry_bytes).hexdigest(),
            "rows": [transport_compat.row_contract(row) for row in rows],
            "selectors": {row["id"]: transport_compat.selector_contract(row) for row in rows}}


def dump_archive(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()


def cmd_compat_entry(args) -> int:
    registry = Path(args.registry).read_bytes()
    snapshot = json.loads(registry)["snapshot"]["id"]
    archive_path = Path(args.archive)
    archive = json.loads(archive_path.read_bytes())
    entry = compat_entry(registry)
    if args.write:
        archive["snapshots"][snapshot] = entry
        archive_path.write_bytes(dump_archive(archive))
        print(f"compat-entry: wrote {snapshot}; archive sha256 "
              f"{hashlib.sha256(archive_path.read_bytes()).hexdigest()}")
        return 0
    have = archive["snapshots"].get(snapshot)
    if have is None:
        print(f"compat-entry: the archive has no {snapshot} entry")
        return 1
    differing = sorted(key for key in entry if entry[key] != have.get(key))
    if differing:
        print(f"compat-entry: {snapshot} differs in {', '.join(differing)}")
        return 1
    print(f"compat-entry: {snapshot} matches the archive")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    fetch = sub.add_parser("fetch")
    fetch.add_argument("--slug", default="grok-4-7")
    fetch.add_argument("--out", required=True)
    merge = sub.add_parser("merge")
    merge.add_argument("--inputs", nargs="+", required=True, help="saved single-page extracts")
    merge.add_argument("--out", required=True)
    merge.add_argument("--base", help="同版加列：保留此合併抽取的既有紀錄，只新增模型")
    build = sub.add_parser("build")
    build.add_argument("--extract", required=True)
    build.add_argument("--as-of", required=True)
    build.add_argument("--base", default=str(REGISTRY),
                       help="the registry to re-score; pass the previous snapshot to rebuild from scratch")
    build.add_argument("--approval", default="proposed", choices=("proposed", "approved"))
    build.add_argument("--approval-basis", help="operator/date/quoted approval recorded in the snapshot")
    build.add_argument("--revision", type=int, default=1, help="snapshot number within the as-of day")
    build.add_argument("--out", type=Path, help="write to a new candidate file instead of updating the registry")
    build.add_argument("--domain-strength", type=Path,
                       help="bind a companion for the rebuilt snapshot (requires --out)")
    fill = sub.add_parser("fill")
    fill.add_argument("--extract", required=True, help="the fresh capture")
    fill.add_argument("--earlier", required=True, help="a tracked earlier capture to take withdrawn values from")
    fill.add_argument("--out", required=True)
    report = sub.add_parser("report")
    report.add_argument("--old", required=True, help="the previous registry file")
    matrix = sub.add_parser("matrix")
    matrix.add_argument("--registry", default=str(REGISTRY))
    matrix.add_argument("--routing", default=str(REPO / "routing.yaml"))
    matrix.add_argument("--controller", nargs="+", required=True, help="registry config ids")
    value = sub.add_parser("value")
    value.add_argument("--extract", required=True)
    value.add_argument("--registry", default=str(REGISTRY))
    lanes = sub.add_parser("lanes")
    lanes.add_argument("--extract", required=True)
    lanes.add_argument("--registry", default=str(REGISTRY))
    lanes.add_argument("--routing", default=str(REPO / "routing.yaml"))
    compat = sub.add_parser("compat-entry")
    compat.add_argument("--registry", default=str(REGISTRY))
    compat.add_argument("--archive", default=str(COMPAT_ARCHIVE))
    compat.add_argument("--write", action="store_true",
                        help="add or replace the registry's entry instead of checking it")
    args = parser.parse_args()
    return {"fetch": cmd_fetch, "build": cmd_build, "report": cmd_report, "matrix": cmd_matrix,
            "lanes": cmd_lanes, "value": cmd_value, "fill": cmd_fill, "merge": cmd_merge,
            "compat-entry": cmd_compat_entry}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
