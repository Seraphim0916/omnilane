"""Every program the Antigravity package lists must find what it imports or runs in the package."""
import offline_env  # noqa: F401
import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELEASE_FILES = ROOT / "scripts/antigravity-release-files.txt"
# Directories a listed program loads Python modules from (sys.path inserts in scripts/ and scripts/lib/).
MODULE_DIRS = ("scripts/lib", "scripts", "scripts/runners")
PATH_REFERENCE = re.compile(r"scripts/(?:lib|runners)/[A-Za-z0-9_.-]+\.(?:py|sh|pl)")
PROGRAM_SUFFIXES = {".py", ".sh", ".pl"}


def listed(text: str) -> set[str]:
    return {line for line in text.splitlines() if line and not line.startswith("#")}


def imported_modules(source: str) -> set[str]:
    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            names.add(node.module.split(".")[0])
    return names


def missing(files: set[str]) -> dict[str, set[str]]:
    """Repository files a listed program needs that the package leaves out."""
    gaps: dict[str, set[str]] = {}
    for relative in sorted(files):
        path = ROOT / relative
        if path.suffix not in PROGRAM_SUFFIXES and path.parent.name != "bin":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        needed = {ref for ref in PATH_REFERENCE.findall(text) if (ROOT / ref).is_file()}
        if path.suffix == ".py":
            for name in imported_modules(text):
                for directory in MODULE_DIRS:
                    candidate = f"{directory}/{name}.py"
                    if (ROOT / candidate).is_file():
                        needed.add(candidate)
                        break
        absent = needed - files
        if absent:
            gaps[relative] = absent
    return gaps


class AntigravityReleaseClosureTests(unittest.TestCase):
    def test_listed_programs_find_every_repository_module_they_use(self):
        self.assertEqual(missing(listed(RELEASE_FILES.read_text(encoding="utf-8"))), {})

    def test_leaving_out_a_needed_module_is_caught(self):
        files = listed(RELEASE_FILES.read_text(encoding="utf-8"))
        for module, user in (("scripts/lib/selector_reprobe.py", "scripts/lib/resign.py"),
                             ("scripts/lib/dispatch_confirmation.py", "scripts/lib/aa_policy.py"),
                             ("scripts/lib/grok_json_output.py", "scripts/runners/run-grok.sh")):
            with self.subTest(module=module):
                self.assertIn(module, files)
                self.assertIn(module, missing(files - {module}).get(user, set()))


if __name__ == "__main__":
    unittest.main()
