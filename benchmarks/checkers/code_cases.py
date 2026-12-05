#!/usr/bin/env python3
"""Behavioural checks for model-written Python. ARG selects the case.

Cases: bugfix_window, refactor_pricing, tests_slugify.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import run  # noqa: E402
from _sandbox import Rejected, extract_code, last_line, run_python, screen  # noqa: E402

BUGFIX_HARNESS = """
import os, sys
sys.path.insert(0, os.getcwd())
from solution import moving_average as f
assert f([1, 2, 3, 4], 2) == [1.5, 2.5, 3.5], "basic window"
assert f([1, 2, 3], 3) == [2.0], "window equal to length"
assert f([1, 2], 5) == [], "window larger than list"
assert f([], 1) == [], "empty list"
assert f([4, 4, 4], 1) == [4.0, 4.0, 4.0], "window of one"
for bad in (0, -1):
    try:
        f([1, 2, 3], bad)
    except ValueError:
        pass
    else:
        raise AssertionError("window %d must raise ValueError" % bad)
"""

PRICING_REFERENCE = """
def ref_standard(base, qty):
    total = base * qty
    if qty >= 10:
        total = total * 0.90
    return round(total + 4.99, 2)

def ref_member(base, qty):
    total = base * qty
    if qty >= 10:
        total = total * 0.85
    return round(total + 2.99, 2)

def ref_staff(base, qty):
    total = base * qty
    if qty >= 10:
        total = total * 0.70
    return round(total + 0.0, 2)
"""

PRICING_HARNESS = PRICING_REFERENCE + """
import os, sys
sys.path.insert(0, os.getcwd())
import solution
pairs = (("price_standard", ref_standard), ("price_member", ref_member), ("price_staff", ref_staff))
for base in (0, 1.5, 19.99, 100):
    for qty in (0, 1, 9, 10, 11, 50):
        for name, ref in pairs:
            got = getattr(solution, name)(base, qty)
            want = ref(base, qty)
            assert abs(got - want) < 0.005, "%s(%r, %r) = %r, expected %r" % (name, base, qty, got, want)
"""

SLUGIFY_VARIANTS = {
    "correct": (
        "import re\n\ndef slugify(text):\n"
        "    s = re.sub(r'[^a-z0-9]+', '-', text.lower())\n"
        "    s = s.strip('-')\n"
        "    return s or 'n-a'\n"
    ),
    "no-strip": (
        "import re\n\ndef slugify(text):\n"
        "    s = re.sub(r'[^a-z0-9]+', '-', text.lower())\n"
        "    return s or 'n-a'\n"
    ),
    "empty-returns-blank": (
        "import re\n\ndef slugify(text):\n"
        "    s = re.sub(r'[^a-z0-9]+', '-', text.lower())\n"
        "    return s.strip('-')\n"
    ),
    "no-run-collapse": (
        "import re\n\ndef slugify(text):\n"
        "    s = re.sub(r'[^a-z0-9]', '-', text.lower())\n"
        "    s = s.strip('-')\n"
        "    return s or 'n-a'\n"
    ),
    "no-lowercase": (
        "import re\n\ndef slugify(text):\n"
        "    s = re.sub(r'[^A-Za-z0-9]+', '-', text)\n"
        "    s = s.strip('-')\n"
        "    return s or 'n-a'\n"
    ),
}

UNITTEST_LAUNCHER = (
    "import os, sys, unittest\n"
    "sys.path.insert(0, os.getcwd())\n"
    "result = unittest.main(module='test_model', argv=['x'], exit=False, verbosity=0).result\n"
    "sys.exit(0 if result.wasSuccessful() else 1)\n"
)


def _load(text, allowed):
    code = extract_code(text)
    try:
        tree = screen(code, allowed)
    except SyntaxError as exc:
        return None, None, f"syntax error: {exc.msg}"
    except Rejected as exc:
        return None, None, f"rejected: {exc}"
    return code, tree, ""


def bugfix_window(text):
    code, _tree, problem = _load(text, ("typing", "math"))
    if problem:
        return False, problem
    rc, _out, err, timed_out = run_python({"solution.py": code, "harness.py": BUGFIX_HARNESS}, ["harness.py"])
    if timed_out:
        return False, "timed out"
    return rc == 0, "all cases pass" if rc == 0 else last_line(err)


def _calls_helper(function):
    return any(
        isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "compute_price"
        for node in ast.walk(function)
    )


def refactor_pricing(text):
    code, tree, problem = _load(text, ("typing", "math", "decimal"))
    if problem:
        return False, problem
    functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    helper = functions.get("compute_price")
    if helper is None or len(helper.args.args) != 4:
        return False, "missing compute_price(base, qty, bulk_factor, shipping)"
    for name in ("price_standard", "price_member", "price_staff"):
        function = functions.get(name)
        if function is None:
            return False, f"missing public function {name}"
        if [arg.arg for arg in function.args.args] != ["base", "qty"]:
            return False, f"{name} signature changed"
        statements = [
            node for node in function.body
            if not (isinstance(node, ast.Expr) and isinstance(getattr(node, "value", None), ast.Constant))
        ]
        if not _calls_helper(function) or len(statements) > 2:
            return False, f"{name} must delegate to compute_price in at most two statements"
    rc, _out, err, timed_out = run_python({"solution.py": code, "harness.py": PRICING_HARNESS}, ["harness.py"])
    if timed_out:
        return False, "timed out"
    return rc == 0, "behaviour identical to the reference" if rc == 0 else last_line(err)


def tests_slugify(text):
    code, tree, problem = _load(text, ("unittest", "slugify", "re"))
    if problem:
        return False, problem
    methods = sum(
        1
        for cls in ast.walk(tree)
        if isinstance(cls, ast.ClassDef)
        for node in cls.body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test")
    )
    if methods < 4:
        return False, f"only {methods} test methods (need at least 4)"
    survivors = []
    for name, source in SLUGIFY_VARIANTS.items():
        rc, _out, err, timed_out = run_python(
            {"slugify.py": source, "test_model.py": code, "launcher.py": UNITTEST_LAUNCHER}, ["launcher.py"]
        )
        passed = rc == 0 and not timed_out
        if name == "correct" and not passed:
            return False, "tests fail on the correct implementation: " + last_line(err)
        if name != "correct" and passed:
            survivors.append(name)
    if survivors:
        return False, "mutants survived: " + ", ".join(survivors)
    return True, f"{methods} tests pass on the correct code and kill all 4 mutants"


CASES = {"bugfix_window": bugfix_window, "refactor_pricing": refactor_pricing, "tests_slugify": tests_slugify}


def check(text, arg):
    case = CASES.get(arg)
    if case is None:
        return False, f"unknown case: {arg!r}"
    return case(text)


if __name__ == "__main__":
    raise SystemExit(run(check))
