#!/usr/bin/env python3
"""Behavioural checks for model-written Python. ARG selects the case.

Cases: bugfix_window, refactor_pricing, tests_slugify (smoke tier); ranges_bug, lru_refactor,
rate_limiter (hard tier).

The answer runs only inside the OS sandbox of `_sandbox.py` (exit status 3, "unavailable", where none
exists). The sandboxed child only observes: it runs the answer on inputs this file wrote and reports what came
back on a line carrying a per-run nonce. Every expected value is computed here, in the parent, by reference
code the child never sees, so a pass needs the right outputs and an early exit or crash never passes.
`tests_slugify` is the exception: it must trust the child's own unittest summary (known limit).
"""
from __future__ import annotations

import ast
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import run  # noqa: E402
from _sandbox import Plan, Rejected, extract_code, run_plan, run_proven, screen, tup  # noqa: E402


def moving_average_plan():
    plan = Plan()
    call = lambda *args: [["call", "moving_average", [list(args[0]), args[1]]]]
    plan.add("basic window", call([1, 2, 3, 4], 2), [[1.5, 2.5, 3.5]])
    plan.add("window equal to length", call([1, 2, 3], 3), [[2.0]])
    plan.add("window larger than list", call([1, 2], 5), [[]])
    plan.add("empty list", call([], 1), [[]])
    plan.add("window of one", call([4, 4, 4], 1), [[4.0, 4.0, 4.0]])
    plan.add("non-positive window raises ValueError",
             call([1, 2, 3], 0) + call([1, 2, 3], -1), [{"!": "ValueError"}, {"!": "ValueError"}])
    return plan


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


def pricing_plan():
    plan = Plan(tol=0.005)
    for name, ref in (("price_standard", ref_standard), ("price_member", ref_member), ("price_staff", ref_staff)):
        grid = [(base, qty) for base in (0, 1.5, 19.99, 100) for qty in (0, 1, 9, 10, 11, 50)]
        plan.add(name, [["call", name, [base, qty]] for base, qty in grid], [ref(base, qty) for base, qty in grid])
    return plan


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

def ranges_plan():
    plan = Plan()
    parse = lambda text: ["call", "parse_ranges", [text]]
    plan.add("parse_ranges", [parse("1-3, 5, 7-9"), parse(" 9 - 7 "), parse(""), parse("  ,  ")],
             [[[1, 3], [5, 5], [7, 9]], [[7, 9]], [], []])
    merge = lambda *ranges: ["call", "merge", [[tup(*r) for r in ranges]]]
    plan.add("merge", [merge((1, 3), (4, 6)), merge((5, 5), (1, 2), (3, 3)), merge((1, 10), (2, 3)), merge()],
             [[[1, 6]], [[1, 3], [5, 5]], [[1, 10]], []])
    total = lambda text: ["call", "total_covered", [text]]
    plan.add("total_covered", [total("1-3, 4-6"), total("5,5,5"), total(""), total("10-8, 9-12")], [6, 1, 0, 5])
    rng = random.Random(11)
    steps, want = [], []
    for _ in range(300):
        tokens, covered = [], set()
        for _ in range(rng.randint(0, 6)):
            a, b = rng.randint(0, 30), rng.randint(0, 30)
            tokens.append(rng.choice(["%d-%d" % (a, b), "%d" % a, " %d - %d " % (a, b)]))
            if "-" in tokens[-1]:
                lo, hi = sorted((a, b))
                covered.update(range(lo, hi + 1))
            else:
                covered.add(a)
        text = ",".join(tokens)
        expected, current = [], None
        for value in sorted(covered):
            if current and value == current[1] + 1:
                current[1] = value
            else:
                current = [value, value]
                expected.append(current)
        steps += [total(text), ["chain", ["parse_ranges", "merge"], [text]]]
        want += [len(covered), expected]
    plan.add("randomised cross-check", steps, want)
    return plan


class RefLRU:
    def __init__(self, capacity):
        self.capacity = capacity
        self.items = []

    def get(self, key, default=None):
        for i, (k, v) in enumerate(self.items):
            if k == key:
                self.items.append(self.items.pop(i))
                return v
        return default

    def put(self, key, value):
        if self.capacity <= 0:
            return
        for i, (k, v) in enumerate(self.items):
            if k == key:
                self.items.pop(i)
                break
        else:
            if len(self.items) >= self.capacity:
                self.items.pop(0)
        self.items.append((key, value))

    def keys(self):
        return [k for k, _ in self.items]


def lru_plan():
    plan = Plan()
    rng = random.Random(5)
    for capacity in (-1, 0, 1, 2, 3, 7):
        steps, want = [], []
        for _ in range(60):
            ref = RefLRU(capacity)
            steps.append(["new", "LRUCache", [capacity]])
            want.append(None)
            for _ in range(80):
                key = rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, "a", "b", None, False, True])
                if rng.random() < 0.5:
                    value = rng.randint(0, 99)
                    steps.append(["m", "put", [key, value]])
                    want.append({"*": 0})
                    ref.put(key, value)
                else:
                    default = rng.choice([None, "dflt"])
                    steps.append(["m", "get", [key, default]])
                    want.append(ref.get(key, default))
                steps += [["m", "keys", []], ["len"]]
                want += [ref.keys(), len(ref.items)]
        plan.add("randomised comparison with a reference LRU, capacity %d" % capacity, steps, want)
    return plan


LRU_SPEED = """
import os, sys
sys.path.insert(0, os.getcwd())
import omnilane_harness as h
sol = h.load("solution")
if sol is not None:
    cache = sol.LRUCache(20000)
    for i in range(120000):
        cache.put(i % 30000, i)
        cache.get((i * 7) % 30000)
h.emit({"import_error": h._import_error, "done": sol is not None})
"""


def limiter_plan():
    plan = Plan()
    new = lambda *args: ["new", "SlidingLimiter", list(args)]
    method = lambda name, t: ["m", name, [t]]
    plan.add("constructor validation", [new(0, 5), new(-1, 5), new(3, 0), new(3, -2)], [{"!": "ValueError"}] * 4)
    plan.add("worked example",
             [new(2, 10)] + [method("allow", t) for t in (0, 1, 2)] + [method("count", 2), method("allow", 10),
                                                                        method("allow", 10.5), method("count", 10.5)],
             [None, True, True, False, 2, True, False, 2], strict=True)
    plan.add("window boundary", [new(1, 5), method("allow", 0), method("allow", 4), method("allow", 5), method("count", 5)],
             [None, True, False, True, 1], strict=True)
    rng = random.Random(3)
    steps, want = [], []
    for _ in range(400):
        limit, window = rng.randint(1, 4), rng.randint(1, 6)
        steps.append(new(limit, window))
        want.append(None)
        allowed, t = [], 0
        for _ in range(40):
            t += rng.choice([0, 0, 1, 1, 2, window, window + 1])
            live = [x for x in allowed if x > t - window]
            admitted = len(live) < limit
            steps.append(method("allow", t))
            want.append(admitted)
            if admitted:
                allowed.append(t)
            steps.append(method("count", t))
            want.append(len([x for x in allowed if x > t - window]))
    plan.add("randomised comparison", steps, want)
    return plan


UNITTEST_LAUNCHER = """
import io, os, sys, unittest
sys.path.insert(0, os.getcwd())
from omnilane_harness import emit
result = unittest.main(module="test_model", argv=["x"], exit=False, verbosity=0,
                       testRunner=unittest.TextTestRunner(stream=io.StringIO())).result
emit({"ran": result.testsRun, "ok": result.wasSuccessful(), "skipped": len(result.skipped)})
"""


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
    return (False, problem) if problem else run_plan({"solution.py": code}, moving_average_plan())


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
    return run_plan({"solution.py": code}, pricing_plan())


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
        proven = run_proven({"slugify.py": source, "test_model.py": code}, UNITTEST_LAUNCHER)
        payload = proven.payload or {}
        passed = bool(
            proven.ok and payload.get("ok") is True and payload.get("skipped") == 0
            and isinstance(payload.get("ran"), int) and payload["ran"] >= methods
        )
        if name == "correct" and not passed:
            why = proven.detail if not proven.ok else "a test failed, was skipped or did not run"
            return False, "tests fail on the correct implementation: " + why
        if name != "correct" and passed:
            survivors.append(name)
    if survivors:
        return False, "mutants survived: " + ", ".join(survivors)
    return True, f"{methods} tests pass on the correct code and kill all 4 mutants"



def ranges_bug(text):
    code, _tree, problem = _load(text, ("re", "typing"))
    return (False, problem) if problem else run_plan({"solution.py": code}, ranges_plan(), timeout=20)


def lru_refactor(text):
    code, _tree, problem = _load(text, ("collections", "typing"))
    if problem:
        return False, problem
    passed, detail = run_plan({"solution.py": code}, lru_plan(), timeout=20)
    if not passed:
        return False, detail
    speed = run_proven({"solution.py": code}, LRU_SPEED, timeout=8)  # the parent's own clock decides "O(1)"
    if not speed.ok or speed.payload.get("done") is not True:
        return False, "operations are not O(1): " + (speed.detail if not speed.ok else "did not finish")
    return True, detail


def rate_limiter(text):
    code, _tree, problem = _load(text, ("collections", "typing", "math", "bisect"))
    return (False, problem) if problem else run_plan({"solution.py": code}, limiter_plan(), timeout=20)


CASES = {
    "bugfix_window": bugfix_window, "refactor_pricing": refactor_pricing, "tests_slugify": tests_slugify,
    "ranges_bug": ranges_bug, "lru_refactor": lru_refactor, "rate_limiter": rate_limiter,
}


def check(text, arg):
    case = CASES.get(arg)
    if case is None:
        return False, f"unknown case: {arg!r}"
    return case(text)


if __name__ == "__main__":
    raise SystemExit(run(check))
