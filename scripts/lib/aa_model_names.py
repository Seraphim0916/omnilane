#!/usr/bin/env python3
"""Print the model selectors the AA registry knows, one ``vendor/model`` per line.

``dispatch.sh --validate`` and ``omnilane configure`` use this to classify a
routing candidate's model name. Only vendors that have registry rows are judged;
any other vendor (exec, vote, openai-compatible runners) is skipped, because the
registry does not cover its model strings. Three classes (see ``classify``):

- ``known``: a selector dispatch's target resolution can match. Accepted.
- ``inexact``: a name the registry knows only as a catalog alias (``sonnet``) or
  as a bare model whose rows carry the effort in the id (``gemini-4-neon``).
  Model callers are refused it (``unknown-model-name``); a human operator can
  dispatch it. An exact selector exists, so validate refuses it and the hint
  names the selector (``INEXACT_IS_FAIL``).
- ``unregistered``: a name the registry does not know at all, e.g. a model the
  vendor released after the registry snapshot. Model callers are refused it; a
  human operator can dispatch it. Validate warns and accepts it.

``--refused`` prints the names validate refuses (the inexact class when
``INEXACT_IS_FAIL``), one ``vendor/model`` per line. ``--classify VENDOR MODEL``
prints the class of one name, or ``not-judged`` for a vendor the registry does
not cover.

A name counts as known exactly when dispatch's target resolution
(``aa_policy._runtime_target``) could match it: a row's ``runtime_model`` or one
of its ``candidate_model_ids``. Scored and unknown (unscored) rows both count;
an unscored model is a different refusal (no score), not a typo.

``--suggest VENDOR MODEL`` prints, on one comma-separated line, up to three
known selectors of that vendor that look like MODEL, for the operator hint.
"""
from __future__ import annotations

import argparse
import difflib
import json
import sys
from pathlib import Path


def _names(row: dict) -> set:
    names = set()
    mapping = row.get("transport_mapping")
    if isinstance(mapping, dict):
        runtime = mapping.get("runtime_model")
        if isinstance(runtime, str) and runtime:
            names.add(runtime)
        for candidate in mapping.get("candidate_model_ids", []) or []:
            if isinstance(candidate, str) and candidate:
                names.add(candidate)
    if not names:
        # Rows without a transport mapping (some unscored rows) are only
        # identified by their model field.
        model = row.get("model")
        if isinstance(model, str) and model:
            names.add(model)
    return names


def known(registry: dict) -> set:
    out = set()
    for key in ("scored_configs", "unknown_configs"):
        for row in registry.get(key, []) or []:
            vendor = row.get("vendor") if isinstance(row, dict) else None
            if not isinstance(vendor, str) or not vendor:
                continue
            for name in _names(row):
                out.add((vendor, name))
    return out


# The one switch for the inexact class: True refuses it in validate and
# `configure`, False only warns (as for an unregistered name).
INEXACT_IS_FAIL = True


def inexact(registry: dict, names: set) -> set:
    """Catalog aliases and bare row models that are not themselves selectors."""
    out = set()
    for alias in registry.get("aliases", []) or []:
        if isinstance(alias, dict):
            vendor, model = alias.get("catalog_vendor"), alias.get("catalog_model")
            if isinstance(vendor, str) and vendor and isinstance(model, str) and model:
                out.add((vendor, model))
    for key in ("scored_configs", "unknown_configs"):
        for row in registry.get(key, []) or []:
            if isinstance(row, dict) and isinstance(row.get("vendor"), str) and isinstance(row.get("model"), str):
                out.add((row["vendor"], row["model"]))
    return {entry for entry in out if entry not in names}


def classify(names: set, inexact_names: set, vendor: str, model: str) -> str:
    if not any(v == vendor for v, _ in names):
        return "not-judged"
    if (vendor, model) in names:
        return "known"
    return "inexact" if (vendor, model) in inexact_names else "unregistered"


def suggest(names: set, vendor: str, model: str, limit: int = 3) -> list:
    pool = sorted(name for v, name in names if v == vendor)
    lowered = model.lower()
    contains = [name for name in pool if lowered and lowered in name.lower()]
    close = difflib.get_close_matches(model, pool, n=limit, cutoff=0.5)
    out = []
    # Reverse name order lists newer generations first (claude-sonnet-5-5 before -4-6).
    for name in sorted(contains, reverse=True) + close:
        if name not in out:
            out.append(name)
    return out[:limit]


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--registry", required=True)
    parser.add_argument("--suggest", nargs=2, metavar=("VENDOR", "MODEL"))
    parser.add_argument("--refused", action="store_true")
    parser.add_argument("--classify", nargs=2, metavar=("VENDOR", "MODEL"))
    args = parser.parse_args(argv)
    try:
        registry = json.loads(Path(args.registry).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"omnilane: cannot read AA registry: {exc}", file=sys.stderr)
        return 2
    if not isinstance(registry, dict):
        print("omnilane: AA registry is not a JSON object", file=sys.stderr)
        return 2
    names = known(registry)
    if args.classify:
        print(classify(names, inexact(registry, names), *args.classify))
        return 0
    if args.refused:
        for vendor, name in sorted(inexact(registry, names) if INEXACT_IS_FAIL else ()):
            print(f"{vendor}/{name}")
        return 0
    if args.suggest:
        closest = suggest(names, *args.suggest)
        if closest:
            print(", ".join(closest))
        return 0
    for vendor, name in sorted(names):
        print(f"{vendor}/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
