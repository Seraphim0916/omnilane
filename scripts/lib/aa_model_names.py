#!/usr/bin/env python3
"""Print the model selectors the AA registry knows, one ``vendor/model`` per line.

``dispatch.sh --validate`` uses this to reject a routing candidate whose model
name no registry row can ever match. That is the same ``unknown-model-name``
refusal dispatch gives later, surfaced at configuration time. Only vendors that
have registry rows are listed; validation skips any other vendor (exec, vote,
openai-compatible runners), whose model strings the registry does not cover.

A name counts as known exactly when dispatch's target resolution
(``aa_policy._runtime_target``) could match it: a row's ``runtime_model`` or one
of its ``candidate_model_ids``. Scored and unknown (unscored) rows both count;
an unscored model is a different refusal (no score), not a typo. Catalog
``aliases`` (e.g. ``sonnet``) are not selectors: dispatch refuses them with
``unknown-model-name``, so they are not listed.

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
