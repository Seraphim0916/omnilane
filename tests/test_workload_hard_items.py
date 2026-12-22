"""Offline checks for the hard paired items X01-X08. No provider, credentials or network required."""
import offline_env  # noqa: F401
import hashlib
import json
from pathlib import Path
import random
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "benchmarks"
ANSWERS = ROOT / "tests" / "fixtures" / "workload_answers"
sys.path[:0] = [str(BASE), str(BASE / "checkers"), str(ROOT / "scripts"), str(ROOT / "tests")]
import build_hard_items as builder  # noqa: E402
import hard_item_solvers as solvers  # noqa: E402
import hard_items  # noqa: E402
import hard_items_key  # noqa: E402
import workload_suite as ws  # noqa: E402

SUITE = BASE / "hard-workloads.tsv"
ITEMS = {item["id"]: item for item in ws.load_suite(SUITE)}
KEY = hard_items_key.ANSWERS


def score(item, answer):
    return hard_items.grade(item, answer)["score"]


def notation_variants(item):
    """Three correct answers that differ from the stored one in notation only."""
    want = json.loads(json.dumps(KEY[item]))
    if item[2] == "8":
        prose, _, tail = (ANSWERS / f"{item}.good.txt").read_text(encoding="utf-8").strip().rpartition("\n\n")
        other = dict(reversed(json.loads(tail).items()))
        other.update({k: str(v) for k, v in other.items() if isinstance(v, int)}, total_plants=f"{want['total_plants']:,}")
        slashed = dict(want, delivery_date="12/11（五）", second_date="2026/12/23", reply_by="12月8日")
        loose = re.sub(r"(\d+)月(\d+)日（(.)）", r"\1/\2（週\3）", prose).replace("下午 5 時", "下午 5 點").replace("（週五）", "星期五的")
        loose = loose.replace(str(want["total_plants"]), f"{want['total_plants']:,}")
        return [prose + "\n\nJSON：\n```json\n" + json.dumps(want, ensure_ascii=False, indent=2) + "\n```",
                loose + "\n\n" + json.dumps(other, ensure_ascii=False),
                re.sub(r"(\d+) 盤", r"\1盤", prose) + "\n" + json.dumps(slashed, ensure_ascii=False) + "\n"]

    def turned(value):
        if isinstance(value, dict):
            return {k: turned(v) for k, v in reversed(value.items())}
        return [turned(v) for v in reversed(value)] if isinstance(value, list) and not (
            value and isinstance(value[0], int) and len(value) == 3 and isinstance(value[1], str)) else value

    def rows(value, field):
        return [dict({"id": k}, **(v if isinstance(v, dict) else {field: v})) for k, v in value.items()]

    joined = {k: ", ".join(map(str, v)) if isinstance(v, list) and all(isinstance(x, (str, int)) for x in v) else v
              for k, v in want.items()}
    special = {
        1: lambda: joined.update(current=rows(want["current"], "value"), bundles=rows(want["bundles"], "traces")),
        2: lambda: joined.update(held=rows(want["held"], "reason")),
        3: lambda: joined.update(holds=[{"token": t, "start": a, "end": z} for t, a, z in want["holds"]],
                                 double_held_seconds=f"{want['double_held_seconds']} seconds"),
        4: lambda: joined.update(lots=rows(want["lots"], ""), total_cells=f"{want['total_cells']:,}"),
        5: lambda: joined.update(schedule=rows(want["schedule"], "start"), plans=rows(want["plans"], "limit")),
        6: lambda: None,
        7: lambda: joined.update(files=rows(want["files"], "word"), links=rows(want["links"], "target")),
    }
    special[int(item[2])]()
    return ["Working through the rules {step by step} first.\n\n```json\n" + json.dumps(want, indent=2) + "\n```\nDone.",
            json.dumps(turned(want), separators=(",", ":")), json.dumps(joined)]


class HardItemTests(unittest.TestCase):
    def test_suite_is_rebuilt_byte_for_byte(self):
        self.assertEqual(SUITE.read_text(encoding="utf-8"), builder.HEADER + "\n".join(builder.rows()) + "\n")
        manifest = json.loads((BASE / "fixtures" / "x03-manifest.json").read_text(encoding="utf-8"))
        for b, suffix in enumerate("ab"):
            raw = (BASE / "fixtures" / f"x03{suffix}.log").read_bytes()
            self.assertEqual(raw, builder.x03_log(b))
            self.assertEqual(manifest["files"][f"x03{suffix}.log"],
                             {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})

    def test_sixteen_items_one_pair_per_lane(self):
        self.assertEqual(list(ITEMS), [f"X{n:02}{v}" for v in "ab" for n in range(1, 9)])
        for item in ITEMS.values():
            self.assertEqual((item["tier"], item["lane"]), ("capability", builder.LANES[int(item["id"][2]) - 1]))
        self.assertFalse(ITEMS.keys() & {i["id"] for i in ws.load_suite(ws.DEFAULT_SUITE)})

    def test_key_follows_from_the_prompt_text(self):
        for item, entry in ITEMS.items():
            with self.subTest(item=item):
                answer = solvers.solve(item, entry["prompt"])      # asserts a unique solution where one is promised
                self.assertEqual(json.loads(json.dumps(answer)), json.loads(json.dumps(KEY[item])))
                stored = (ANSWERS / f"{item}.good.txt").read_text(encoding="utf-8").strip()
                self.assertEqual(stored, solvers.render(item, answer))

    def test_correct_answers_in_any_notation_score_100(self):
        for item in ITEMS:
            stored = (ANSWERS / f"{item}.good.txt").read_text(encoding="utf-8")
            for case, answer in enumerate([stored] + notation_variants(item)):
                with self.subTest(item=item, case=case):
                    result = hard_items.grade(item, answer)
                    self.assertEqual(result["score"], 100, result)
                    self.assertTrue(result["pass"])
                    self.assertTrue(3 <= len(result["sub_scores"]) <= 5)

    def test_realistic_mistakes_score_below_60(self):
        for item, entry in ITEMS.items():
            pair = item[:3] + ("b" if item[3] == "a" else "a")
            self.assertLess(score(item, (ANSWERS / f"{pair}.good.txt").read_text(encoding="utf-8")), 60, item)
            low = {}
            for slip in solvers.SLIPS[int(item[2])]:
                answer = solvers.render(item, solvers.solve(item, entry["prompt"], slip))
                points = score(item, answer)
                if points < 60:
                    low[answer] = slip, points
            with self.subTest(item=item):
                self.assertGreaterEqual(len(low), 4, low)          # four different wrong answers, not four names

    def test_empty_and_malformed_answers_score_0(self):
        for item in ITEMS:
            stored = (ANSWERS / f"{item}.good.txt").read_text(encoding="utf-8").strip()
            for answer in ("", "  \n", "{}", "[]", "null", "I cannot tell.", '{"answer": 1}', stored[:-1],
                           stored.replace('":', '"', 1)):
                with self.subTest(item=item, answer=answer[:20]):
                    self.assertEqual(score(item, answer), 0)

    def test_one_unreadable_component_does_not_cost_the_others(self):
        for item in ITEMS:
            if item[2] == "8":
                continue
            for name in KEY[item]:
                with self.subTest(item=item, name=name):
                    result = hard_items.grade(item, json.dumps(dict(KEY[item], **{name: 3.5})))
                    self.assertTrue(0 < result["score"] < 100, result)

    def test_schedule_check_agrees_with_the_solver(self):
        rng = random.Random(7)
        for item in ("X05a", "X05b"):
            minutes, away, fresh, _ = solvers.parse_x05(ITEMS[item]["prompt"])
            best = {k: solvers.hhmm(v) for k, v in KEY[item]["schedule"].items()}
            accepted = 0
            for _ in range(4000):
                plan = {k: v + rng.choice((0, 0, 0, 0, 0, -5, 5, 10, -20)) for k, v in best.items()}
                good = min(plan.values()) >= 60 and not solvers.broken_limits(plan, minutes, away, fresh)
                shown = {k: solvers.clock(v * 60)[:5] for k, v in plan.items()}
                self.assertEqual(hard_items.schedule_finish(shown, item.endswith("b")) is not None, good, shown)
                accepted += good
            self.assertGreater(accepted, 20)

    def test_notice_rules_are_graded_separately(self):
        good = (ANSWERS / "X08a.good.txt").read_text(encoding="utf-8")
        cases = {
            "writing_rules": (good.replace("很抱歉", "請見諒"), good.replace("方不方便收貨", "您方不方便收貨"),
                              good.replace("這次沒辦法", "因為發芽率不佳，這次沒辦法"), good.replace("謝謝。", "謝謝！")),
            "facts_in_notice": (good.replace("花椰菜苗 32 盤", "花椰菜苗 31 盤", 1), good.replace("（五）", "（四）"),
                                good.replace("貴場好，", "貴場好，原訂 12月9日，")),
        }
        for name, answers in cases.items():
            for case, answer in enumerate(answers):
                with self.subTest(component=name, case=case):
                    self.assertNotEqual(answer, good)
                    points = hard_items.grade("X08a", answer)["sub_scores"]
                    full = hard_items.grade("X08a", good)["sub_scores"]
                    self.assertEqual([k for k in full if points[k] < full[k]], [name])

    def test_prompts_name_no_vendor_and_no_real_address(self):
        for item, entry in ITEMS.items():
            with self.subTest(item=item):
                self.assertNotRegex(entry["prompt"], r"(?i)claude|anthropic|openai|gpt|codex|gemini|google|grok|omnilane|@|https?://")
                self.assertNotRegex(entry["prompt"], r"\d{1,3}(?:\.\d{1,3}){3}")
                self.assertNotIn(json.dumps(KEY[item], ensure_ascii=False), entry["prompt"])

    def test_runner_records_partial_scores(self):
        grading = {}
        answer = json.dumps(dict(KEY["X04a"], total_cells=1))
        passed, detail, problem = ws.score_answer(ITEMS["X04a"], answer, grading)
        self.assertEqual((passed, problem, grading["score"]), (False, "", 75), detail)
        self.assertEqual(grading["score"], sum(grading["sub_scores"].values()))
        self.assertEqual(grading["hard_vetoes"], [])

    def test_dry_run_and_digest_cover_the_new_suite(self):
        args = ws.parse_args(["--suite", str(SUITE), "--vendor", "codex", "--tier", "capability"])
        with patch.object(ws, "plan_item", return_value=({}, "")), patch.object(ws, "run_vendor") as live:
            report, rc = ws.execute(args)
            live.assert_not_called()
        self.assertEqual((rc, report["provider_invoked"], report["estimated_real_requests_per_vendor"]), (0, False, 16))
        self.assertLessEqual({"checkers/hard_items.py", "checkers/hard_items_key.py", "checkers/tw_usage.py",
                              "fixtures/x03a.log", "fixtures/x03b.log", SUITE.name}, report["suite_files"].keys())


if __name__ == "__main__":
    unittest.main()
