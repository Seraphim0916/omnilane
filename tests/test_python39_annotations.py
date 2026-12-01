"""Python 3.9 still runs omnilane (macOS /usr/bin/python3); catch 3.10-only annotations under any interpreter.

`def f() -> str | None` raises TypeError when Python 3.9 defines the function,
unless the module has `from __future__ import annotations`. CI has a 3.9 cell,
but local runs use a newer python3, so this static check makes them see it too.
"""
import offline_env  # noqa: F401
import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def python_files():
    for path in sorted([*ROOT.glob("scripts/**/*.py"), *ROOT.glob("tests/*.py"), *ROOT.glob("bin/*")]):
        if path.suffix == ".py" or path.read_bytes()[:64].startswith(b"#!") and b"python" in path.read_bytes()[:64]:
            yield path


def _has_union(node) -> bool:
    return node is not None and any(isinstance(n, ast.BinOp) and isinstance(n.op, ast.BitOr)
                                    for n in ast.walk(node))


def evaluated_union_annotations(source: str) -> list[int]:
    """Lines whose annotation 3.9 evaluates and that use `X | Y`."""
    tree = ast.parse(source)
    if any(isinstance(n, ast.ImportFrom) and n.module == "__future__"
           and any(a.name == "annotations" for a in n.names) for n in tree.body):
        return []
    lines = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = node.args
            every = [*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg]
            if _has_union(node.returns) or any(a is not None and _has_union(a.annotation) for a in every):
                lines.append(node.lineno)
    # Module- and class-level variable annotations are evaluated too; function-local ones are not.
    scopes = [tree, *(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef))]
    for scope in scopes:
        for node in scope.body:
            if isinstance(node, ast.AnnAssign) and _has_union(node.annotation):
                lines.append(node.lineno)
    return sorted(lines)


class Python39AnnotationTests(unittest.TestCase):
    def test_no_module_needs_python_310_to_define_its_annotations(self):
        found = {}
        for path in python_files():
            lines = evaluated_union_annotations(path.read_text(encoding="utf-8", errors="replace"))
            if lines:
                found[str(path.relative_to(ROOT))] = lines
        self.assertEqual(found, {}, "add `from __future__ import annotations` or use Optional/Union")

    def test_the_check_catches_the_pr_232_regression(self):
        bad = 'import json\n\ndef text_of(response, rc: int) -> str | None:\n    return None\n'
        self.assertEqual(evaluated_union_annotations(bad), [3])
        self.assertEqual(evaluated_union_annotations("from __future__ import annotations\n" + bad), [])
        self.assertEqual(evaluated_union_annotations("class A:\n    x: int | None = None\n"), [2])
        self.assertEqual(evaluated_union_annotations("def f():\n    y: int | None = None\n"), [])


if __name__ == "__main__":
    unittest.main()
