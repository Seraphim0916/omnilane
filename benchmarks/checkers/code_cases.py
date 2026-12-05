#!/usr/bin/env python3
"""Behavioural checks for model-written Python. ARG selects the case.

Cases: bugfix_window, refactor_pricing, tests_slugify (smoke tier); ranges_bug, lru_refactor,
rate_limiter (hard tier).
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

RANGES_HARNESS = """
import os, random, sys
sys.path.insert(0, os.getcwd())
from solution import parse_ranges, merge, total_covered
assert parse_ranges("1-3, 5, 7-9") == [(1, 3), (5, 5), (7, 9)], "basic parse"
assert parse_ranges(" 9 - 7 ") == [(7, 9)], "reversed range is normalised"
assert parse_ranges("") == [] and parse_ranges("  ,  ") == [], "blank text"
assert merge([(1, 3), (4, 6)]) == [(1, 6)], "touching ranges merge"
assert merge([(5, 5), (1, 2), (3, 3)]) == [(1, 3), (5, 5)], "sorted, touching merged, gap kept"
assert merge([(1, 10), (2, 3)]) == [(1, 10)], "contained range"
assert merge([]) == []
assert total_covered("1-3, 4-6") == 6
assert total_covered("5,5,5") == 1
assert total_covered("") == 0
assert total_covered("10-8, 9-12") == 5
rng = random.Random(11)
for _ in range(300):
    tokens, covered = [], set()
    for _ in range(rng.randint(0, 6)):
        a, b = rng.randint(0, 30), rng.randint(0, 30)
        tokens.append(rng.choice(["%d-%d" % (a, b), "%d" % a, " %d - %d " % (a, b)]))
        if "-" in tokens[-1]:
            lo, hi = sorted((a, b)); covered.update(range(lo, hi + 1))
        else:
            covered.add(a)
    text = ",".join(tokens)
    assert total_covered(text) == len(covered), "total_covered(%r)" % text
    expected, run = [], None
    for v in sorted(covered):
        if run and v == run[1] + 1:
            run[1] = v
        else:
            run = [v, v]; expected.append(run)
    assert merge(parse_ranges(text)) == [tuple(r) for r in expected], "merge(%r)" % text
"""

LRU_REFERENCE = """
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
    def __len__(self):
        return len(self.items)
"""

LRU_HARNESS = LRU_REFERENCE + """
import os, random, sys, time
sys.path.insert(0, os.getcwd())
from solution import LRUCache
rng = random.Random(5)
for capacity in (-1, 0, 1, 2, 3, 7):
    for _ in range(60):
        a, b = LRUCache(capacity), RefLRU(capacity)
        for _ in range(80):
            key = rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, "a", "b", None, False, True])
            if rng.random() < 0.5:
                value = rng.randint(0, 99)
                a.put(key, value); b.put(key, value)
            else:
                default = rng.choice([None, "dflt"])
                assert a.get(key, default) == b.get(key, default), "get mismatch"
            assert a.keys() == b.keys(), "keys order mismatch cap=%r" % capacity
            assert len(a) == len(b), "len mismatch"
cache = LRUCache(20000)
start = time.process_time()
for i in range(120000):
    cache.put(i % 30000, i)
    cache.get((i * 7) % 30000)
assert time.process_time() - start < 4.0, "operations are not O(1): too slow"
"""

LIMITER_HARNESS = """
import os, random, sys
sys.path.insert(0, os.getcwd())
from solution import SlidingLimiter
for bad in ((0, 5), (-1, 5), (3, 0), (3, -2)):
    try:
        SlidingLimiter(*bad)
    except ValueError:
        pass
    else:
        raise AssertionError("SlidingLimiter%r must raise ValueError" % (bad,))
s = SlidingLimiter(2, 10)
assert [s.allow(t) for t in (0, 1, 2)] == [True, True, False], "limit reached"
assert s.count(2) == 2, "denied calls are not recorded"
assert s.allow(10) is True, "the event at t=0 expires exactly at t=10; the denied call at t=2 was not recorded"
assert s.allow(10.5) is False, "t=1 and t=10 are both live at t=10.5"
assert s.count(10.5) == 2
s = SlidingLimiter(1, 5)
assert s.allow(0) is True and s.allow(4) is False and s.allow(5) is True, "boundary: t - window expires"
assert s.count(5) == 1
rng = random.Random(3)
for _ in range(400):
    limit, window = rng.randint(1, 4), rng.randint(1, 6)
    s, allowed, t = SlidingLimiter(limit, window), [], 0
    for _ in range(40):
        t += rng.choice([0, 0, 1, 1, 2, window, window + 1])
        live = [x for x in allowed if x > t - window]
        want = len(live) < limit
        assert s.allow(t) == want, "allow(%r) limit=%r window=%r" % (t, limit, window)
        if want:
            allowed.append(t)
        assert s.count(t) == len([x for x in allowed if x > t - window]), "count(%r)" % t
"""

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



def _run_harness(code, harness):
    rc, _out, err, timed_out = run_python({"solution.py": code, "harness.py": harness}, ["harness.py"], timeout=20)
    if timed_out:
        return False, "timed out"
    return rc == 0, "all checks pass" if rc == 0 else last_line(err)


def ranges_bug(text):
    code, _tree, problem = _load(text, ("re", "typing"))
    return (False, problem) if problem else _run_harness(code, RANGES_HARNESS)


def lru_refactor(text):
    code, _tree, problem = _load(text, ("collections", "typing"))
    return (False, problem) if problem else _run_harness(code, LRU_HARNESS)


def rate_limiter(text):
    code, _tree, problem = _load(text, ("collections", "typing", "math", "bisect"))
    return (False, problem) if problem else _run_harness(code, LIMITER_HARNESS)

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
