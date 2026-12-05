#!/usr/bin/env python3
"""Print the model selectors the AA registry knows, one ``vendor/model`` per line.

``dispatch.sh --validate`` uses this to reject a routing candidate whose model
name no registry row can ever match. That is the same ``unknown-model-name``
refusal dispatch gives later, surfaced at configuration time. Only vendors that
have registry rows are listed; validation skips any other vendor (exec, vote,
openai-compatible runners), whose model strings the registry does not cover.

Scored and unknown (unscored) rows both count as known names: an unscored model
is a different refusal (no score), not a typo.
"""
from __future__ import annotations

import argparse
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


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--registry", required=True)
    args = parser.parse_args(argv)
    try:
        registry = json.loads(Path(args.registry).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"omnilane: cannot read AA registry: {exc}", file=sys.stderr)
        return 2
    if not isinstance(registry, dict):
        print("omnilane: AA registry is not a JSON object", file=sys.stderr)
        return 2
    for vendor, name in sorted(known(registry)):
        print(f"{vendor}/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
