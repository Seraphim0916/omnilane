import offline_env  # noqa: F401
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

from offline_env import fixture_environment_with_isolated_tools

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "workload_suite.py"
SUITE = ROOT / "benchmarks" / "real-workloads.tsv"
CHECKERS = ROOT / "benchmarks" / "checkers"
ANSWERS = ROOT / "tests" / "fixtures" / "workload_answers"

sys.path.insert(0, str(CHECKERS))
import _sandbox  # noqa: E402
import code_cases  # noqa: E402
import numbered_steps  # noqa: E402
import ordered_mentions  # noqa: E402
import token_set  # noqa: E402
import tw_usage  # noqa: E402

spec = importlib.util.spec_from_file_location("workload_suite_under_test", SCRIPT)
suite_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(suite_module)


def routing_lanes():
    lanes = set()
    for line in (ROOT / "routing.yaml").read_text(encoding="utf-8").splitlines():
        match = re.match(r"^([a-z][a-z0-9-]*):\s", line)
        if match:
            lanes.add(match.group(1))
    return lanes


class SuiteFileTests(unittest.TestCase):
    def test_cron_independent_remedies_and_filename_boundaries(self):
        for answer in (
            "Cron runs with PATH=/usr/bin:/bin, which lacks /usr/local/bin. Instead of modifying PATH, call /usr/local/bin/rsync directly in run.sh.",
            "Cron's default PATH omits /usr/local/bin, so rsync is not found. Use /usr/local/bin/rsync in run.sh so there is no need to update PATH.",
            "Cron starts jobs without /usr/local/bin in PATH. Replace rsync with /usr/local/bin/rsync to avoid changing PATH.",
            "Cron's PATH is short. Don't change PATH, use /usr/local/bin/rsync directly.",
            "Cron's PATH is short. Avoid the absolute path, prepend /usr/local/bin to PATH.",
        ):
            with self.subTest(answer=answer):
                self.assertTrue(ordered_mentions.cron(answer)[0])
        for answer in (
            "Cron's PATH is minimal. Do not modify run.sh to use /usr/local/bin/rsync.",
            "Cron's PATH lacks /usr/local/bin and run.sh never uses an absolute path.",
            "Cron's PATH has no /usr/local/bin, and run.sh omits the full path.",
            "Cron's PATH is restricted; you should not invoke /usr/local/bin/rsync directly.",
            "Cron's PATH is minimal; avoid /usr/local/bin/rsync and copy rsync into /usr/bin.",
            "Cron's PATH lacks /usr/local/bin, and never rely on an absolute path; move rsync to /bin.",
            "Cron's PATH is minimal. Use /usr/local/bin/rsync. Do not hardcode the absolute path.",
            "Cron's PATH is minimal. Prepend /usr/local/bin to PATH. Don't edit PATH.",
            "Use the full path.", "Instead of modifying PATH, specify the full path.",
        ):
            with self.subTest(answer=answer):
                self.assertFalse(ordered_mentions.cron(answer)[0])
        for phrase in ("must not run", "should not invoke", "skip calling", "cannot invoke",
                       "can't run", "fails to use", "doesn't use", "avoids using", "omits"):
            with self.subTest(phrase=phrase):
                self.assertFalse(ordered_mentions.cron(f"Cron PATH is short. The script {phrase} /usr/local/bin/rsync.")[0])

    def test_plan_punctuation_row_predicates_and_trigger_choices(self):
        spec = self.by_id("plan-rename-column")["scoring"]["arg"]
        lines = (ANSWERS / "plan-rename-column.good.txt").read_text(encoding="utf-8").splitlines()

        def accepted(*changes):
            plan = lines.copy()
            for line in changes:
                plan[int(line[0])-1] = line
            return ordered_mentions.check("\n".join(plan), spec)[0]

        for line in (
            "1. Add display_name, a nullable column, to users.",
            "1. Add (online) a nullable display_name column.",
            "3. Backfill rows where display_name is not populated.",
            "3. Backfill display_name in batches with no trigger.",
            "2. Deploy dual-write application code writing both columns without using a database trigger.",
            "3. Backfill display_name where display_name is null.",
            "3. Backfill display_name in batches; triggers are not needed.",
        ):
            with self.subTest(line=line):
                self.assertTrue(accepted(line))
        for state in ("null", "populated", "copied", "backfilled", "synced", "migrated", "set", "present"):
            with self.subTest(state=state):
                self.assertTrue(accepted(f"3. Backfill rows where display_name is not {state}."))
        for line in (
            "4. Switch reads to display_name and do not stop: keep old writers running.",
            "5. Drop fullname column; do not wait and remove fullname immediately.",
            "5. Drop fullname (while old writers are active).",
            "3. Backfill is unnecessary.", "3. Backfill is not needed.",
        ):
            with self.subTest(line=line):
                self.assertFalse(accepted(line))
        self.assertFalse(accepted("2. Deploy code without a trigger.", "3. Triggers are not needed."))
        self.assertFalse(accepted("2. Deploy code without a trigger.", "3. Inspect rows where display_name is not populated."))

    def test_tw_modals_allow_modifiers_but_not_reversals(self):
        good = (ANSWERS / "h-zh-tw-usage.good.txt").read_text(encoding="utf-8")
        old = "無法登入網路平台，也無法觀看影片或下載資訊檔案"
        self.assertIn(old, good)
        for phrase in ("無法登入網路開放平台、觀看影片或下載資訊檔案", "無法正常登入網路平台、觀看影片或下載資訊檔案",
                       "無法正常登入、觀看影片或下載網路資訊檔案", "未能正常登入網路平台、觀看影片或下載資訊檔案",
                       "不能正常登入網路平台、觀看影片或下載資訊檔案", "無法登入網路平台、觀看影片或下載資訊檔案"):
            with self.subTest(phrase=phrase):
                self.assertTrue(tw_usage.check(good.replace(old, phrase), "")[0])
        self.assertFalse(tw_usage.check("2027年3月8日23:00至3月9日01:30伺服器與資料庫軟體升級重啟，網路預設設定不變，使用者無法登入，但可線上觀看影片或下載資訊，洽help@example.com。", "")[0])
        for phrase in ("但可線上觀看", "但可正常觀看", "但可免費觀看", "期間正常提供觀看",
                       "升級期間可觀看", "但可於首頁觀看", "但能透過網頁觀看", "但開放使用者觀看"):
            with self.subTest(phrase=phrase):
                self.assertFalse(tw_usage.check(good.replace("也無法觀看", phrase), "")[0])
        for phrase in ("，但可先下載", "，且能隨時下載"):
            with self.subTest(phrase=phrase):
                self.assertFalse(tw_usage.check(good.replace("或下載", phrase), "")[0])

    def test_cron_diagnoses_are_not_prohibitions(self):
        for answer in (
            "Cron's default PATH does not include /usr/local/bin, so rsync is not found. Use /usr/local/bin/rsync in run.sh.",
            "Cron runs without /usr/local/bin in PATH. Fix it by calling /usr/local/bin/rsync.",
            "Cron does not have /usr/local/bin in its PATH. Prepend /usr/local/bin to PATH in run.sh.",
            "run.sh does not use an absolute path and cron's PATH lacks /usr/local/bin. Replace rsync with /usr/local/bin/rsync.",
        ):
            with self.subTest(answer=answer):
                self.assertTrue(ordered_mentions.cron(answer)[0])
        for answer in (
            "Cron PATH does not include /usr/local/bin.",
            "run.sh does not use an absolute path and cron's PATH lacks /usr/local/bin.",
            "PATH is fine, do not use an absolute path.", "PATH is OK. Use /usr/local/bin/rsync.",
            "Cron PATH is short. Don't call /usr/local/bin/rsync.",
            "Cron PATH is short. Never set PATH=/usr/local/bin:$PATH.",
            "Avoid setting PATH, use an absolute path instead.",
            "No need to update PATH. Use /usr/local/bin/rsync.",
            "Instead of modifying PATH, specify the full path.",
        ):
            with self.subTest(answer=answer):
                self.assertFalse(ordered_mentions.cron(answer)[0])

    def test_plan_distinguishes_guards_from_skipped_actions(self):
        spec = self.by_id("plan-rename-column")["scoring"]["arg"]
        plan = ("1. Add a nullable display_name column without adding a NOT NULL constraint (do not drop fullname yet).\n"
                "2. Deploy dual-write code writing both fullname and display_name.\n"
                "3. Backfill display_name from fullname in batches without blocking writes.\n"
                "4. Switch reads to display_name and stop old writers so we do not write to fullname anymore.\n"
                "5. Drop fullname column in a final migration.")
        self.assertTrue(ordered_mentions.check(plan, spec)[0])
        other = plan.replace("without blocking writes", "to avoid locking writes").replace(
            "and stop old writers so we do not write to fullname anymore", "(writes to fullname are not needed)")
        self.assertTrue(ordered_mentions.check(other, spec)[0])
        for action, replacement in (
            ("1. Add", "1. Do not add"), ("5. Drop", "5. Never drop"),
            ("Switch reads", "Do not switch reads"), ("Backfill", "Skip backfill"),
            ("Backfill", "Do not backfill"), ("Backfill", "Proceed without backfilling"),
            ("Backfill", "Omit populating"), ("Backfill", "Backfill is not needed for"),
            ("Deploy dual-write", "Skip sync and deploy"), ("Deploy dual-write", "Do not use a trigger for"),
            ("Deploy dual-write", "No dual-write or sync needed"),
            ("stop old writers", "keep old writers running"),
            ("in a final migration", "immediately"), ("in a final migration", "while old writers live"),
        ):
            with self.subTest(replacement=replacement):
                self.assertFalse(ordered_mentions.check(plan.replace(action, replacement), spec)[0])

    def test_tw_compounds_and_clause_local_defaults(self):
        good = (ANSWERS / "h-zh-tw-usage.good.txt").read_text(encoding="utf-8")
        for word in ("功能", "效能", "許可", "可能", "性能", "技能", "智能", "能力", "能量", "能源", "能見度",
                     "認可", "儘可", "盡可", "即可", "寧可", "可愛", "可惜", "可怕", "可靠", "可行", "可取"):
            answer = good.replace("，也無法觀看", f"與使用各項{word}、觀看")
            with self.subTest(word=word):
                self.assertTrue(tw_usage.check(answer, "")[0])
        self.assertTrue(tw_usage.check(good.replace("不會改變", "維持不變"), "")[0])
        for old, new in (("也無法觀看", "可觀看"), ("或下載", "或能下載"),
                         ("不會改變", "將會重設，但網址不會改變"),
                         ("不會改變", "將被還原,但網址不會改變"),
                         ("不會改變", "將重置、網址不會改變"),
                         ("不會改變", "維持不變後將調整")):
            with self.subTest(new=new):
                self.assertFalse(tw_usage.check(good.replace(old, new), "")[0])

    @classmethod
    def setUpClass(cls):
        cls.items = suite_module.load_suite(SUITE)

    def test_suite_has_nineteen_smoke_and_ten_hard_items_with_unique_ids(self):
        ids = [item["id"] for item in self.items]
        self.assertEqual(len(ids), len(set(ids)))
        tiers = [item["tier"] for item in self.items]
        # round 1 made ten hard items; nine that the cheap control passed 3/3 were reclassified smoke
        # and nine harder ones (h2-*) replaced them, once (see benchmarks/README.md).
        self.assertEqual((19, 10), (tiers.count("smoke"), tiers.count("hard")))

    def by_id(self, item_id):
        return next(item for item in self.items if item["id"] == item_id)

    def test_hard_tier_covers_the_requested_lanes(self):
        lanes = [item["lane"] for item in self.items if item["tier"] == "hard"]
        self.assertGreaterEqual(lanes.count("hardest-coding"), 3)
        self.assertGreaterEqual(lanes.count("hard-judgment"), 2)
        self.assertGreaterEqual(lanes.count("long-context"), 2)
        for lane in ("bulk-mechanical", "taste-final", "consult"):
            self.assertGreaterEqual(lanes.count(lane), 1)
        for item in self.items:
            if item["tier"] == "hard" and "{{fixture" in item["prompt"]:
                self.fail("unresolved fixture in " + item["id"])

    def test_long_context_items_are_actually_long(self):
        for item_id in ("h2-count-log", "h2-hop-contact"):
            self.assertGreater(len(self.by_id(item_id)["prompt"].encode("utf-8")), 12000)

    def test_every_lane_exists_in_the_routing_table(self):
        lanes = routing_lanes()
        for item in self.items:
            with self.subTest(item=item["id"]):
                self.assertIn(item["lane"], lanes)

    def test_prompts_are_self_contained_and_machine_neutral(self):
        for item in self.items:
            with self.subTest(item=item["id"]):
                prompt = item["prompt"]
                self.assertNotIn("{{fixture", prompt)
                for marker in ("/Users/", "/home/", "/private/", "~/", "C:\\"):
                    self.assertNotIn(marker, prompt)
                self.assertLessEqual(len(prompt.encode("utf-8")), 24000 if item["tier"] == "smoke" else 65536)

    def test_every_item_has_a_good_and_a_bad_answer_that_the_scorer_tells_apart(self):
        for item in self.items:
            with self.subTest(item=item["id"]):
                good = (ANSWERS / (item["id"] + ".good.txt")).read_text(encoding="utf-8")
                bad = (ANSWERS / (item["id"] + ".bad.txt")).read_text(encoding="utf-8")
                passed, detail, problem = suite_module.score_answer(item, good)
                if problem == "unavailable":
                    self.skipTest("this item runs model code and the OS sandbox is unavailable: " + detail)
                self.assertEqual("", problem, detail)
                self.assertTrue(passed, detail)
                passed, detail, problem = suite_module.score_answer(item, bad)
                self.assertEqual("", problem, detail)
                self.assertFalse(passed, detail)

    def test_categories_cover_the_requested_kinds_of_work(self):
        categories = {item["category"] for item in self.items}
        for wanted in ("bug-fix", "refactor", "test-writing", "shell-ops-diagnosis", "config-review",
                       "long-document-summary", "zh-tw-writing", "data-extraction", "code-review", "planning",
                       "bulk-edit", "long-document-question"):
            self.assertIn(wanted, categories)

    def test_decode_prompt_handles_escapes_and_fixtures(self):
        fixtures = Path(tempfile.mkdtemp(prefix="omnilane-fx-"))
        self.addCleanup(shutil.rmtree, str(fixtures), True)
        (fixtures / "note.txt").write_text("line1\nline2\n", encoding="utf-8")
        decoded = suite_module.decode_prompt("a\\nb\\tc\\\\d {{fixture:note}}", fixtures)
        self.assertEqual("a\nb\tc\\d line1\nline2", decoded)
        with self.assertRaises(suite_module.SuiteError):
            suite_module.decode_prompt("{{fixture:absent}}", fixtures)

    def test_malformed_rows_are_rejected(self):
        directory = Path(tempfile.mkdtemp(prefix="omnilane-bad-suite-"))
        self.addCleanup(shutil.rmtree, str(directory), True)
        path = directory / "suite.tsv"
        bad_rows = (
            "only\tsix\tfields\there\tx\ty",
            "Bad_Id\tsmoke\tcat\tlane\t10\tregex:x\tprompt",
            "ok\tmedium\tcat\tlane\t10\tregex:x\tprompt",
            "ok\tsmoke\tcat\tlane\t0\tregex:x\tprompt",
            "ok\tsmoke\tcat\tlane\t10\tregex:(\tprompt",
            "ok\tsmoke\tcat\tlane\t10\tchecker:nope\tprompt",
            "ok\tsmoke\tcat\tlane\t10\tmagic:x\tprompt",
            "ok\tsmoke\tcat\tlane\t10\tregex:x\t   ",
        )
        for row in bad_rows:
            with self.subTest(row=row):
                path.write_text(row + "\n", encoding="utf-8")
                with self.assertRaises(suite_module.SuiteError):
                    suite_module.load_suite(path)


class CheckerTests(unittest.TestCase):
    def test_sandbox_rejects_unsafe_snippets_before_running_them(self):
        unsafe = (
            "import os\nos.system('true')\n",
            "import subprocess\n",
            "from os import path\n",
            "open('x', 'w')\n",
            "exec('1')\n",
            "x = ().__class__.__bases__\n",
            "getattr(object, 'x')\n",
            "__import__('os')\n",
        )
        for code in unsafe:
            with self.subTest(code=code):
                with self.assertRaises(_sandbox.Rejected):
                    _sandbox.screen(code, ("typing",))

    def test_sandbox_allows_plain_code_and_extracts_fences(self):
        code = _sandbox.extract_code("text\n```python\ndef f(x):\n    return x + 1\n```\nmore")
        self.assertEqual("def f(x):\n    return x + 1\n", code)
        _sandbox.screen(code, ())

    def test_token_set_ignores_filler_and_case(self):
        self.assertEqual({"3", "11"}, token_set.tokens("Lines 3 and 11."))
        self.assertEqual({"permitrootlogin"}, token_set.tokens("`PermitRootLogin`"))
        self.assertTrue(token_set.check("3, 11", "3,11")[0])
        self.assertFalse(token_set.check("3", "3,11")[0])
        self.assertFalse(token_set.check("3, 11, 12", "3,11")[0])

    def test_numbered_steps_accepts_swapped_adjacent_stages_and_rejects_wrong_order(self):
        stages = json.dumps([["add"], ["backfill", "both"], ["drop"]])
        order_a = "1. Add the column\n2. Backfill it\n3. Write to both\n4. Drop the old one\n"
        order_b = "1. Add the column\n2. Write to both\n3. Backfill it\n4. Drop the old one\n"
        wrong = "1. Drop the old one\n2. Backfill it\n3. Write to both\n4. Add the column\n"
        self.assertTrue(numbered_steps.check(order_a, stages)[0])
        self.assertTrue(numbered_steps.check(order_b, stages)[0])
        self.assertFalse(numbered_steps.check(wrong, stages)[0])
        self.assertFalse(numbered_steps.check("1. Add\n2. Backfill\n3. Both\n", stages)[0])

    def test_ordered_mentions_accepts_different_valid_splits_and_rejects_bad_plans(self):
        spec = json.dumps({"steps": 3, "first": "add", "last": "drop",
                           "stages": ["add", "backfill|trigger", "read", "drop"]})
        merged = "1. Add the column\n2. Add a trigger and backfill\n3. Switch reads, then drop the old column\n"
        self.assertTrue(ordered_mentions.check(merged, spec)[0])
        ok = "1. Add the column\n2. Backfill via a trigger; reads move over\n3. Drop the old column\n"
        self.assertTrue(ordered_mentions.check(ok, spec)[0])
        early_drop = "1. Add the column\n2. Drop it and read later\n3. Backfill and drop\n"
        self.assertFalse(ordered_mentions.check(early_drop, spec)[0])
        self.assertFalse(ordered_mentions.check("1. Add\n2. Drop\n", spec)[0])
        self.assertFalse(ordered_mentions.check(ok, "not json")[0])

    def test_checker_programs_print_one_json_verdict(self):
        answer = Path(tempfile.mkdtemp(prefix="omnilane-answer-")) / "answer.txt"
        self.addCleanup(shutil.rmtree, str(answer.parent), True)
        answer.write_text("3, 11\n", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(CHECKERS / "token_set.py"), str(answer), "3,11"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(True, json.loads(result.stdout.decode())["pass"])
        usage = subprocess.run(
            [sys.executable, str(CHECKERS / "token_set.py")],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
        )
        self.assertEqual(2, usage.returncode)


FAKE_DISPATCH = r"""#!/usr/bin/env bash
printf '%s\n' "$*" >> "$FAKE_LOG"
if [[ "${1:-}" == "--list" ]]; then
  printf 'quality: claude fake-model high\nspeed: claude fake-fast low\n'
  exit 0
fi
lane="" ; vendor="" ; mode="" ; dry=0 ; background=0 ; model="fake-model" ; effort="high"
args=("$@")
for ((i = 0; i < ${#args[@]}; i++)); do
  case "${args[i]}" in
    --dry-run) dry=1 ;;
    --background) background=1 ;;
    --vendor) vendor="${args[i+1]}"; i=$((i + 1)) ;;
    --model) model="${args[i+1]}"; i=$((i + 1)) ;;
    --effort) effort="${args[i+1]}"; i=$((i + 1)) ;;
    --mode|--timeout|--workdir) i=$((i + 1)) ;;
    --single-shot) ;;
    *) lane="${args[i]}"; break ;;
  esac
done
if [[ -n "${FAKE_REFUSE:-}" ]]; then
  echo "omnilane: refused: $FAKE_REFUSE" >&2
  exit 1
fi
if [[ "$dry" == 1 ]]; then
  printf 'dry_run=yes\nlane=%s\nvendor=%s\nmodel=%s\neffort=%s\nprovider_invoked=no\n' "$lane" "$vendor" "$model" "$effort"
  exit 0
fi
job="20261205-000000-$$-$RANDOM"
dir="$OMNILANE_HOME/jobs/$job"
mkdir -p "$dir"
printf '{"lane":"%s","vendor":"%s","model":"%s","effort":"%s"}' "$lane" "$vendor" "$model" "$effort" > "$dir/meta.json"
cat "$FAKE_ANSWERS/$lane.txt" > "$dir/out.txt"
printf '{"duration_api_ms":1200,"total_cost_usd":0.01,"usage":{"input_tokens":50,"output_tokens":%s,"cache_read_input_tokens":7}}' "${FAKE_OUTPUT_TOKENS:-20}" > "$dir/out.txt.result.json"
printf '0' > "$dir/exit"
echo "$job"
"""

FAKE_JOBS = r"""#!/usr/bin/env bash
printf 'jobs %s\n' "$*" >> "$FAKE_LOG"
if [[ "${1:-}" == "cancel" ]]; then
  exit 0
fi
if [[ "${1:-}" == "wait" ]]; then
  [[ -z "${FAKE_WAIT_SLEEP:-}" ]] || sleep "$FAKE_WAIT_SLEEP"
  echo "done exit=${FAKE_JOB_EXIT:-0}"
  exit "${FAKE_JOB_EXIT:-0}"
fi
exit 2
"""

BROKEN_CHECKER = "#!/usr/bin/env python3\nprint('not json')\n"


class SlugifyScoringTests(unittest.TestCase):
    """tests-slugify scores literal checks read from the answer; the answer itself is never run."""

    @staticmethod
    def score(body):
        text = "```python\nimport unittest\nfrom slugify import slugify\n\nclass T(unittest.TestCase):\n" + body + "```\n"
        return code_cases.tests_slugify(text)

    GOOD = (
        "    def test_a(self):\n        self.assertEqual(slugify('Hello World'), 'hello-world')\n"
        "    def test_b(self):\n        self.assertEqual('a-b', slugify('a  --  b'))\n"
        "    def test_c(self):\n        self.assertEqual(slugify('  !!Hi!!  '), 'hi')\n"
        "    def test_d(self):\n        self.assertEqual(slugify('???'), 'n-a')\n"
        "        self.assertEqual(slugify('ABC 123'), 'abc-123')\n"
    )

    def test_literal_checks_in_either_argument_order_pass(self):
        self.assertEqual((True, "5 literal checks pass on the correct code and kill all 4 mutants"), self.score(self.GOOD))

    def test_a_loop_over_a_literal_table_counts_row_by_row(self):
        body = (
            "    def test_a(self):\n        self.assertTrue(True)\n"
            "    def test_b(self):\n        self.assertTrue(True)\n"
            "    def test_c(self):\n        self.assertTrue(True)\n"
            "    def test_d(self):\n"
            "        for text, want in [('Hello World', 'hello-world'), ('a  --  b', 'a-b'), ('  !!Hi!!  ', 'hi'),\n"
            "                           ('???', 'n-a'), ('ABC 123', 'abc-123')]:\n"
            "            with self.subTest(text=text):\n                self.assertEqual(slugify(text), want)\n"
        )
        self.assertTrue(self.score(body)[0])

    def test_class_of_forged_summaries_has_nothing_to_forge(self):
        # Four empty tests that print a forged result line and read the implementation (parsed, never run).
        body = "".join("    def test_%s(self):\n        pass\n" % name for name in "abcd")
        body += "    print('RESULT 0 {\"ok\": true, \"ran\": 4, \"skipped\": 0}')\n"
        passed, detail = self.score(body)
        self.assertFalse(passed)
        self.assertIn("found only 0 checks", detail)

    def test_class_of_checks_that_are_not_literals_earns_nothing(self):
        body = "    def test_a(self):\n        self.assertEqual(slugify(open_source()), expected())\n" * 1
        for name in "bcd":
            body += "    def test_%s(self):\n        self.assertEqual(slugify(ref), want)\n        self.assertEqual(slugify(a + b), 'x')\n" % name
        passed, detail = self.score(body)
        self.assertFalse(passed)
        self.assertIn("found only 0 checks", detail)

    def test_repeating_one_check_counts_once(self):
        body = "".join("    def test_%s(self):\n        self.assertEqual(slugify('A b'), 'a-b')\n" % name for name in "abcd")
        passed, detail = self.score(body)
        self.assertFalse(passed)
        self.assertIn("found only 1 checks", detail)

    def test_a_wrong_expectation_fails_on_the_correct_implementation(self):
        passed, detail = self.score(self.GOOD.replace("'hello-world'", "'hello world'"))
        self.assertFalse(passed)
        self.assertIn("correct implementation returns 'hello-world'", detail)

    def test_checks_that_miss_a_mutant_name_the_survivor(self):
        body = "".join(
            "    def test_%s(self):\n        self.assertEqual(slugify('%s'), '%s')\n" % (name, word, word)
            for name, word in zip("abcd", ("one", "two", "three", "four")))
        passed, detail = self.score(body)
        self.assertFalse(passed)
        self.assertIn("mutants survived", detail)

    def test_a_deeply_nested_test_file_is_a_failed_check_not_a_crash(self):
        # 30000 chained additions: CPython 3.9 parses it and fails while walking the tree,
        # newer CPython fails inside ast.parse itself. Both must come back as a normal verdict.
        body = self.GOOD + "    def test_deep(self):\n        x = " + " + ".join(["1"] * 30000) + "\n"
        passed, detail = self.score(body)
        self.assertFalse(passed)
        self.assertIn("too deeply", detail)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory(prefix="omnilane-workload-test-")
        self.addCleanup(self.tempdir.cleanup)
        self.root = Path(self.tempdir.name)
        self.repo = self.root / "repo"
        (self.repo / "scripts").mkdir(parents=True)
        for name, body in (("dispatch.sh", FAKE_DISPATCH), ("jobs.sh", FAKE_JOBS)):
            path = self.repo / "scripts" / name
            path.write_text(body, encoding="utf-8")
            path.chmod(0o755)
        self.home = self.root / "home"
        (self.home / "jobs").mkdir(parents=True)
        self.answers = self.root / "answers"
        self.answers.mkdir()
        self.log = self.root / "calls.log"
        (self.answers / "quality.txt").write_text("ALPHA\n", encoding="utf-8")
        (self.answers / "speed.txt").write_text("WRONG\n", encoding="utf-8")
        self.suite_dir = self.root / "suite"
        shutil.copytree(CHECKERS, self.suite_dir / "checkers")
        (self.suite_dir / "checkers" / "broken.py").write_text(BROKEN_CHECKER, encoding="utf-8")
        (self.suite_dir / "fixtures").mkdir()
        self.suite = self.suite_dir / "suite.tsv"
        self.suite.write_text(
            "alpha\tsmoke\tgreeting\tquality\t50\tregex:^ALPHA\\s*$\tReply exactly ALPHA.\n"
            "beta\tsmoke\tgreeting\tspeed\t50\tregex:^BETA\\s*$\tReply exactly BETA.\n"
            "gamma\thard\tgreeting\tquality\t50\tchecker:broken\tReply anything.\n",
            encoding="utf-8",
        )

    def run_suite(self, *args, extra_env=None):
        env = fixture_environment_with_isolated_tools(self)
        env.update(
            {
                "OMNILANE_WORKLOAD_REPO": str(self.repo),
                "OMNILANE_HOME": str(self.home),
                "FAKE_LOG": str(self.log),
                "FAKE_ANSWERS": str(self.answers),
            }
        )
        env.update(extra_env or {})
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--suite", str(self.suite), *args],
            cwd=ROOT, env=env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120,
        )

    def calls(self):
        return self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []

    def test_default_is_dry_run_with_a_request_estimate_and_no_provider_call(self):
        result = self.run_suite("--json", "--vendor", "claude")
        self.assertEqual(0, result.returncode, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual("dry-run", report["mode"])
        self.assertFalse(report["provider_invoked"])
        self.assertEqual(3, report["estimated_real_requests_per_vendor"])
        vendor = report["vendors"][0]
        self.assertEqual(3, vendor["estimated_real_requests"])
        self.assertTrue(all(r["status"] == "planned" for r in vendor["results"]))
        self.assertEqual("fake-model", vendor["results"][0]["model"])
        self.assertTrue(all("--background" not in call for call in self.calls()))
        self.assertTrue(all(call.startswith("--dry-run") or call.startswith("--list") for call in self.calls()))
        self.assertEqual([], list((self.home / "jobs").iterdir()))

    def test_dry_run_item_filter_and_cap_shrink_the_estimate(self):
        result = self.run_suite("--json", "--vendor", "claude", "--item", "alpha", "--item", "beta",
                                "--max-items-per-vendor", "1")
        self.assertEqual(0, result.returncode, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(1, report["estimated_real_requests_per_vendor"])
        self.assertEqual(["alpha"], [r["id"] for r in report["vendors"][0]["results"]])

    def test_real_run_needs_vendor_cap_and_output_file(self):
        for args in (
            ("--run",),
            ("--run", "--vendor", "claude"),
            ("--run", "--vendor", "claude", "--max-items-per-vendor", "1"),
            ("--run", "--vendor", "claude", "--out", str(self.root / "r.json")),
        ):
            with self.subTest(args=args):
                result = self.run_suite(*args)
                self.assertEqual(2, result.returncode)
                self.assertEqual([], self.calls())

    def test_limits_on_parallelism_and_overrides(self):
        for args in (
            ("--jobs", "3"), ("--jobs", "0"), ("--timeout", "5"), ("--max-items-per-vendor", "51"),
            ("--model", "m"), ("--vendor", "a", "--vendor", "b", "--effort", "low"),
        ):
            with self.subTest(args=args):
                self.assertEqual(2, self.run_suite(*args).returncode)

    def test_real_run_respects_the_cap_scores_answers_and_records_usage(self):
        # Put the broken decoy second. A biased prefix now fails this test:
        # the capped run must select alpha (smoke) and beta (hard).
        alpha, beta, gamma = self.suite.read_text().splitlines()
        self.suite.write_text("\n".join((alpha, gamma.replace("\thard\t", "\tsmoke\t"),
                                         beta.replace("\tsmoke\t", "\thard\t"))) + "\n")
        out_json = self.root / "result.json"
        result = self.run_suite("--run", "--vendor", "claude", "--max-items-per-vendor", "2",
                                "--jobs", "2", "--label", "unit", "--out", str(out_json))
        self.assertEqual(0, result.returncode, result.stderr)
        submits = [call for call in self.calls() if "--background" in call]
        self.assertEqual(2, len(submits))
        self.assertTrue(all("--mode advise" in call and "--vendor claude" in call for call in submits))
        report = json.loads(out_json.read_text(encoding="utf-8"))
        self.assertEqual("run", report["mode"])
        records = {r["id"]: r for r in report["vendors"][0]["results"]}
        self.assertEqual(["alpha", "beta"], sorted(records))
        self.assertEqual("passed", records["alpha"]["status"])
        self.assertEqual("failed", records["beta"]["status"])
        alpha = records["alpha"]
        self.assertEqual((50, 20, 7), (alpha["input_tokens"], alpha["output_tokens"], alpha["cache_read_tokens"]))
        self.assertEqual("fake-model", alpha["model"])
        self.assertEqual("unit", alpha["label"])
        self.assertFalse(alpha["over_cap"])
        self.assertIsNotNone(alpha["latency_s"])
        summary = report["vendors"][0]["summary"]
        self.assertEqual((1, 1, 50.0), (summary["passed"], summary["failed"], summary["pass_rate_scored"]))

    def test_tsv_output_and_over_cap_flag(self):
        out_tsv = self.root / "result.tsv"
        result = self.run_suite("--run", "--vendor", "claude", "--item", "alpha", "--max-items-per-vendor", "1",
                                "--out", str(out_tsv), extra_env={"FAKE_OUTPUT_TOKENS": "900"})
        self.assertEqual(0, result.returncode, result.stderr)
        rows = [line.split("\t") for line in out_tsv.read_text(encoding="utf-8").splitlines()]
        header, row = rows[0], dict(zip(rows[0], rows[1]))
        self.assertIn("output_tokens", header)
        self.assertEqual("passed", row["status"])
        self.assertEqual("True", row["over_cap"])

    def test_model_and_effort_overrides_are_passed_through(self):
        out = self.root / "override.json"
        result = self.run_suite("--run", "--vendor", "claude", "--model", "cheap-model", "--effort", "low",
                                "--item", "alpha", "--max-items-per-vendor", "1", "--out", str(out))
        self.assertEqual(0, result.returncode, result.stderr)
        submit = [call for call in self.calls() if "--background" in call][0]
        self.assertIn("--model cheap-model", submit)
        self.assertIn("--effort low", submit)
        record = json.loads(out.read_text(encoding="utf-8"))["vendors"][0]["results"][0]
        self.assertEqual("cheap-model", record["model"])

    def test_refused_dispatch_is_reported_not_scored(self):
        out = self.root / "refused.json"
        result = self.run_suite("--run", "--vendor", "claude", "--item", "alpha", "--max-items-per-vendor", "1",
                                "--out", str(out), extra_env={"FAKE_REFUSE": "above ceiling"})
        self.assertEqual(1, result.returncode)
        record = json.loads(out.read_text(encoding="utf-8"))["vendors"][0]["results"][0]
        self.assertEqual("unavailable", record["status"])
        self.assertIn("above ceiling", record["detail"])
        self.assertFalse(record["passed"])

    def test_failed_job_is_an_error_not_a_failed_answer(self):
        out = self.root / "jobfail.json"
        result = self.run_suite("--run", "--vendor", "claude", "--item", "alpha", "--max-items-per-vendor", "1",
                                "--out", str(out), extra_env={"FAKE_JOB_EXIT": "3"})
        self.assertEqual(1, result.returncode)
        report = json.loads(out.read_text(encoding="utf-8"))
        record = report["vendors"][0]["results"][0]
        self.assertEqual("error", record["status"])
        self.assertEqual(1, report["vendors"][0]["summary"]["not_scored"])
        self.assertIsNone(report["vendors"][0]["summary"]["pass_rate_scored"])

    def test_broken_checker_is_flagged_and_never_counts_as_a_pass(self):
        out = self.root / "checker.json"
        result = self.run_suite("--run", "--vendor", "claude", "--item", "gamma", "--max-items-per-vendor", "1",
                                "--out", str(out))
        self.assertEqual(1, result.returncode)
        record = json.loads(out.read_text(encoding="utf-8"))["vendors"][0]["results"][0]
        self.assertEqual("checker_error", record["status"])
        self.assertFalse(record["passed"])

    def test_tier_filter_and_repeats_scale_the_estimate_and_pass_counts(self):
        result = self.run_suite("--json", "--vendor", "claude", "--tier", "smoke", "--repeats", "3")
        self.assertEqual(0, result.returncode, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(6, report["estimated_real_requests_per_vendor"])
        self.assertEqual(["alpha", "beta"], [r["id"] for r in report["vendors"][0]["results"]])
        out = self.root / "repeats.json"
        result = self.run_suite("--run", "--vendor", "claude", "--tier", "smoke", "--repeats", "3", "--jobs", "2",
                                "--max-items-per-vendor", "2", "--out", str(out))
        self.assertEqual(0, result.returncode, result.stderr)
        vendor = json.loads(out.read_text(encoding="utf-8"))["vendors"][0]
        self.assertEqual(6, len(vendor["results"]))
        self.assertEqual({"alpha": {"pass_count": "3/3", "not_scored": 0}, "beta": {"pass_count": "0/3", "not_scored": 0}},
                         vendor["summary"]["per_item"])
        self.assertEqual([1, 1, 2, 2, 3, 3], sorted(r["repeat"] for r in vendor["results"]))
        self.assertEqual(6, len([call for call in self.calls() if "--background" in call]))

    def test_repeat_and_request_limits(self):
        self.assertEqual(2, self.run_suite("--repeats", "6").returncode)
        self.assertEqual(2, self.run_suite("--repeats", "0").returncode)
        self.assertEqual(2, self.run_suite("--tier", "medium").returncode)
        rows = "".join(f"i{n}\tsmoke\tcat\tquality\t50\tregex:x\tReply x.\n" for n in range(30, 52))
        self.suite.write_text(rows, encoding="utf-8")
        refused = self.run_suite("--vendor", "claude", "--repeats", "5", "--max-items-per-vendor", "50")
        self.assertEqual(2, refused.returncode)
        self.assertIn("exceeds the ceiling", refused.stderr)

    def test_unknown_item_is_a_usage_error(self):
        result = self.run_suite("--item", "nope", "--vendor", "claude")
        self.assertEqual(2, result.returncode)
        self.assertIn("unknown item id", result.stderr)

    def test_terminal_ctrl_c_reaches_the_whole_process_group_and_still_cancels_the_job(self):
        self.run_interrupted(whole_group=True)

    def test_ctrl_c_stops_scheduling_cancels_inflight_and_keeps_partial_results(self):
        self.run_interrupted(whole_group=False)

    def run_interrupted(self, whole_group):
        rows = "".join(f"i{n}\tsmoke\tcat\tquality\t50\tregex:^ALPHA\\s*$\tReply ALPHA.\n" for n in range(1, 7))
        self.suite.write_text(rows, encoding="utf-8")
        env = fixture_environment_with_isolated_tools(self)
        env.update({"OMNILANE_WORKLOAD_REPO": str(self.repo), "OMNILANE_HOME": str(self.home),
                    "FAKE_LOG": str(self.log), "FAKE_ANSWERS": str(self.answers), "FAKE_WAIT_SLEEP": "20"})
        out = self.root / "interrupted.json"

        def default_sigint():
            signal.signal(signal.SIGINT, signal.SIG_DFL)  # a CI shell may have left SIGINT ignored

        proc = subprocess.Popen(
            [sys.executable, str(SCRIPT), "--suite", str(self.suite), "--run", "--vendor", "claude",
             "--max-items-per-vendor", "6", "--jobs", "1", "--out", str(out)],
            cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, preexec_fn=default_sigint,
            start_new_session=whole_group,
        )
        self.addCleanup(lambda: proc.poll() is None and proc.kill())
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline and not any(c.startswith("jobs wait") for c in self.calls()):
            time.sleep(0.1)
        self.assertTrue(any(c.startswith("jobs wait") for c in self.calls()), "the first item never started waiting")
        if whole_group:
            os.killpg(proc.pid, signal.SIGINT)  # what a terminal does: runner and `jobs wait` both get it
        else:
            proc.send_signal(signal.SIGINT)
        _stdout, stderr = proc.communicate(timeout=60)
        self.assertEqual(130, proc.returncode, stderr)
        report = json.loads(out.read_text(encoding="utf-8"))
        self.assertTrue(report["interrupted"])
        records = report["vendors"][0]["results"]
        self.assertEqual(6, len(records))
        self.assertEqual(["cancelled"] * 6, [r["status"] for r in records])
        self.assertEqual(1, len([c for c in self.calls() if "--background" in c]), "queued items must not be sent")
        self.assertTrue(any(c.startswith("jobs cancel") for c in self.calls()), "the in-flight job was not cancelled")
        self.assertIn("partial results written", stderr)

    def test_missing_sandbox_stops_before_any_request_for_code_running_items(self):
        row = "code1\tsmoke\tbug-fix\tquality\t50\tchecker:code_cases:bugfix_window\tFix it.\n"
        self.suite.write_text(row, encoding="utf-8")
        out = self.root / "nosandbox.json"
        result = self.run_suite("--run", "--vendor", "claude", "--max-items-per-vendor", "1", "--out", str(out),
                                extra_env={"OMNILANE_CHECKER_SANDBOX": "off"})
        self.assertEqual(2, result.returncode)
        self.assertIn("need the OS sandbox", result.stderr)
        self.assertFalse(any("--background" in c for c in self.calls()), "no request may be sent")
        dry = self.run_suite("--json", "--vendor", "claude", extra_env={"OMNILANE_CHECKER_SANDBOX": "off"})
        self.assertEqual(0, dry.returncode, dry.stderr)
        self.assertIn("disabled", json.loads(dry.stdout)["sandbox"])

    def test_vendor_discovery_reads_the_routing_list(self):
        result = self.run_suite("--json")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(["claude"], [v["vendor"] for v in json.loads(result.stdout)["vendors"]])


class ReleaseWiringTests(unittest.TestCase):
    def test_new_programs_are_in_the_release_file_list(self):
        listed = set((ROOT / "scripts" / "antigravity-release-files.txt").read_text(encoding="utf-8").split())
        for relative in ("scripts/workload_suite.py", "benchmarks/real-workloads.tsv",
                         "benchmarks/fixtures/incident-report.txt", "benchmarks/checkers/_common.py",
                         "benchmarks/checkers/_sandbox.py", "benchmarks/checkers/code_cases.py",
                         "benchmarks/checkers/token_set.py", "benchmarks/checkers/json_equal.py",
                         "benchmarks/checkers/zh_tw_notice.py", "benchmarks/checkers/numbered_steps.py",
                         "benchmarks/checkers/ordered_mentions.py", "benchmarks/checkers/exact_text.py",
                         "benchmarks/checkers/regex_cases.py", "benchmarks/fixtures/event-log.txt",
                         "benchmarks/fixtures/handbook-contacts.txt", "benchmarks/fixtures/inventory.txt",
                         "benchmarks/checkers/expected/h2-trace-closures.txt",
                         "benchmarks/checkers/expected/h2-trace-state.txt",
                         "benchmarks/checkers/expected/h2-apply-edits.txt",
                         "benchmarks/checkers/tw_usage.py", "benchmarks/checkers/order_constraints.py",
                         "benchmarks/fixtures/runbook-windows.txt", "benchmarks/fixtures/runbook-pager.txt",
                         "benchmarks/fixtures/bulk-rename-source.txt", "benchmarks/checkers/expected/bulk-rename.txt",
                         "benchmarks/checkers/expected/extract-orders.json"):
            with self.subTest(path=relative):
                self.assertIn(relative, listed)
                self.assertTrue((ROOT / relative).is_file())

    def test_cli_exposes_the_subcommand(self):
        text = (ROOT / "bin" / "omnilane").read_text(encoding="utf-8")
        self.assertIn("workload-suite)", text)
        self.assertIn("scripts/workload_suite.py", text)


if __name__ == "__main__":
    unittest.main()
