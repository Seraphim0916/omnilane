"""Offline checks for the hard items X01-X08, pairs a and b, and the harder X01c-X07c. No provider, credentials or network required."""
import offline_env  # noqa: F401
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import random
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
import hard_notice_cases as notices  # noqa: E402
import hard_item_solvers_c as solvers_c  # noqa: E402
import hard_items_key  # noqa: E402
import workload_suite as ws  # noqa: E402

SUITE = BASE / "hard-workloads.tsv"
ITEMS = {item["id"]: item for item in ws.load_suite(SUITE)}
KEY = hard_items_key.ANSWERS


def score(item, answer):
    return hard_items.grade(item, answer)["score"]


def stored(item):
    return (ANSWERS / f"{item}.good.txt").read_text(encoding="utf-8").strip()


def written(item, obj):
    """An answer to the item with this object at the end."""
    prose = stored(item).rpartition("\n\n")[0] + "\n\n" if item[2] == "8" else ""
    return prose + json.dumps(obj, ensure_ascii=False)


def notation_variants(item):
    """Correct answers with only the allowed differences: blanks, a code fence, key order, 41.0 for 41."""
    want, lead = json.loads(json.dumps(KEY[item])), ""
    if item[2] == "8":
        lead = stored(item).rpartition("\n\n")[0] + "\n\n"

    def turned(value):
        if isinstance(value, dict):
            return {k: turned(v) for k, v in reversed(value.items())}
        row = isinstance(value, list) and len(value) == 3 and isinstance(value[1], str) and ":" in value[1]
        return [turned(v) for v in reversed(value)] if isinstance(value, list) and not row else value

    def floats(value):
        if isinstance(value, dict):
            return {k: floats(v) for k, v in value.items()}
        if isinstance(value, list):
            return [floats(v) for v in value]
        return float(value) if isinstance(value, int) and not isinstance(value, bool) else value

    first = lead or "Working through the rules {step by step} first.\n\n"
    return [first + "```json\n" + json.dumps(want, indent=2, ensure_ascii=False) + "\n```" + ("" if lead else "\nDone."),
            lead + json.dumps(turned(want), separators=(",", ":"), ensure_ascii=False),
            lead + json.dumps(floats(want), ensure_ascii=False),
            lead + json.dumps(want, ensure_ascii=False) + "\n\n" + json.dumps(dict(reversed(want.items())), ensure_ascii=False)]


def altered(value):
    """Every version of a JSON value in which one name or number is written differently."""
    if isinstance(value, dict):
        for key, inner in value.items():
            for new in altered(inner):
                yield dict(value, **{key: new})
            yield {(k + "!" if k == key else k): v for k, v in value.items()}
        yield {k: False for k in value}
    elif isinstance(value, list):
        for i, inner in enumerate(value):
            for new in altered(inner):
                yield value[:i] + [new] + value[i + 1:]
        yield {str(v): False for v in value}
    elif value is None or isinstance(value, bool):
        yield str(value)
    elif isinstance(value, (int, float)):
        yield from (-value or 1, f"{value} units", f"{value}萬", value + 0.5)
    else:
        yield from ("!" + value, value + " PM", "非" + value, [value, "01:00"])


def mistaken(value, rng):
    """The same shape with one well-formed but wrong value."""
    if isinstance(value, dict) and value:
        key = rng.choice(sorted(value))
        return dict(value, **{key: mistaken(value[key], rng)})
    if isinstance(value, list):
        if not value or isinstance(value[0], str) and ":" not in value[0]:
            return value + ["other"]
        i = rng.randrange(len(value))
        return value[:i] + [mistaken(value[i], rng)] + value[i + 1:]
    if isinstance(value, int):
        return value + 1
    if value and value[-3:-2] == ":":
        return value[:-2] + ("35" if value[-2:] != "35" else "40")
    return "other"


class HardItemTests(unittest.TestCase):
    def test_suite_is_rebuilt_byte_for_byte(self):
        self.assertEqual(SUITE.read_text(encoding="utf-8"), builder.HEADER + "\n".join(builder.rows()) + "\n")
        manifest = json.loads((BASE / "fixtures" / "x03-manifest.json").read_text(encoding="utf-8"))
        for suffix, data in (("a", builder.x03_log(0)), ("b", builder.x03_log(1)), ("c", builder.x03c_log())):
            raw = (BASE / "fixtures" / f"x03{suffix}.log").read_bytes()
            self.assertEqual(raw, data)
            self.assertEqual(manifest["files"][f"x03{suffix}.log"],
                             {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})

    def test_one_pair_per_lane_and_seven_harder_items(self):
        self.assertEqual(list(ITEMS), [f"X{n:02}{v}" for v in "abc" for n in range(1, 9) if (n, v) != (8, "c")])
        for item in ITEMS.values():
            self.assertEqual((item["tier"], item["lane"]), ("capability", builder.LANES[int(item["id"][2]) - 1]))
        self.assertFalse(ITEMS.keys() & {i["id"] for i in ws.load_suite(ws.DEFAULT_SUITE)})

    def test_key_follows_from_the_prompt_text(self):
        for item, entry in ITEMS.items():
            with self.subTest(item=item):
                answer = solvers.solve(item, entry["prompt"])      # asserts a unique solution where one is promised
                self.assertEqual(json.loads(json.dumps(answer)), json.loads(json.dumps(KEY[item])))
                self.assertEqual(stored(item), solvers.render(item, answer))

    def test_allowed_differences_score_100(self):
        for item in ITEMS:
            for case, answer in enumerate([stored(item)] + notation_variants(item)):
                with self.subTest(item=item, case=case):
                    result = hard_items.grade(item, answer)
                    self.assertEqual(result["score"], 100, result)
                    self.assertTrue(result["pass"])

    def test_any_other_way_to_write_a_value_loses(self):
        for item in ITEMS:
            worst = 0
            for obj in altered(json.loads(json.dumps(KEY[item]))):
                worst = max(worst, score(item, written(item, obj)))
            with self.subTest(item=item):
                self.assertLess(worst, 100 if item[3] == "c" else 90)

    def test_answers_that_the_review_found_too_cheap(self):
        def change(item, **new):
            return item, json.loads(json.dumps(dict(KEY[item], **new)))

        key = json.loads(json.dumps(KEY))
        holds = key["X03a"]["holds"]
        cases = [
            change("X01a", current=dict(key["X01a"]["current"], T3=key["X01a"]["current"]["T3"].replace("#", ""))),
            change("X02a", valid_waivers=key["X02a"]["valid_waivers"] + ["R09"]),
            change("X02b", valid_waivers=[w for w in key["X02b"]["valid_waivers"] if w != "R12"]),
            change("X03a", holds=[[t, "01:00:00", "02:00:00"] for t, _, _ in holds] + holds),
            change("X03a", double_held_seconds=f"{key['X03a']['double_held_seconds']} minutes"),
            change("X04b", lots=[dict(v, lot=k) for k, v in key["X04b"]["lots"].items()]),
            change("X05a", schedule={k: v + ":59" for k, v in key["X05a"]["schedule"].items()}),
            change("X06a", misleading=[s for s in key["X06a"]["misleading"] if s != "billing"]),
            change("X06b", misleading=[s for s in key["X06b"]["misleading"] if s != "billing"]),
            change("X07a", files={k.replace("/", "").replace(".", ""): v for k, v in key["X07a"]["files"].items()}),
            change("X07b", denied=[-n for n in key["X07b"]["denied"]]),
            change("X08a", delivery_date="2025-12-11", second_date="2025-12-23", reply_by="2025-12-08"),
        ]
        for case, (item, obj) in enumerate(cases):
            with self.subTest(case=case, item=item):
                self.assertNotEqual(obj, key[item])
                self.assertLess(score(item, written(item, obj)), 90)

    def test_two_different_final_objects_score_0(self):
        for item in ITEMS:
            for other in ('{"answer": "unknown"}', json.dumps(dict(KEY[item], **{next(iter(KEY[item])): None}))):
                for answer in (stored(item) + "\n" + other, other + "\n" + stored(item)):
                    with self.subTest(item=item, other=other[:20]):
                        self.assertEqual(score(item, answer), 0)

    def test_the_same_object_twice_is_one_answer_but_another_order_is_another_answer(self):
        for item in ITEMS:
            if item[2] != "8":
                self.assertEqual(score(item, json.dumps(KEY[item]) + "\n" + json.dumps(KEY[item])), 100)
        one, two = {"values": ["J1", "J2"]}, {"values": ["J2", "J1"]}
        self.assertFalse(hard_items.same(one, two))
        self.assertTrue(hard_items.same({"a": 1, "b": [41.0]}, {"b": [41], "a": 1}))

    def test_ordinary_taiwan_dates_and_times(self):
        base = notices.GOOD_A["model wording 4"]
        tail = "\n\n" + json.dumps(KEY["X08a"], ensure_ascii=False)
        for old, new in (("12月11日", "115年12月11日"), ("12月11日", "民國115年12月11日"), ("12月11日", "115/12/11"),
                         ("星期", "禮拜"), ("星期", "週"), ("日（", "號（"), ("上午", "早上"),
                         ("下午5時", "下午五點"), ("下午5時", "下午5點整"), ("下午5時", "17時"), ("下午5時", "17:00")):
            with self.subTest(new=new):
                self.assertIn(old, base)
                self.assertEqual(score("X08a", base.replace(old, new) + tail), 100)
        for wrong in ("114年12月11日", "2025年12月11日", "115/12/12"):
            with self.subTest(wrong=wrong):
                self.assertLess(score("X08a", base.replace("12月11日", wrong) + tail), 90)

    def test_a_key_or_row_given_twice_with_different_values_loses_its_component(self):
        lots = json.dumps(KEY["X04a"]["lots"])
        twice = json.dumps(KEY["X04a"]).replace(lots, '{"L02": {"bench": "B1", "trays": 1}, ' + lots[1:])
        self.assertEqual(hard_items.grade("X04a", twice)["sub_scores"]["final_lots"], 0)
        for item in ("X03a", "X03c"):
            rows = KEY[item]["holds"]
            same = json.dumps(dict(KEY[item], holds=rows + rows[:1]))
            self.assertEqual(score(item, same), 100)
            clash = json.dumps(dict(KEY[item], holds=rows + [[rows[0][0], rows[0][1], "04:00:00"]]))
            self.assertEqual(hard_items.grade(item, clash)["sub_scores"]["holds"], 0)

    def test_realistic_mistakes_cost_points(self):
        for item, entry in ITEMS.items():
            other = item[:3] + {"a": "b", "b": "a", "c": "a"}[item[3]]
            self.assertLess(score(item, stored(other)), 60, item)
            low = {}
            for slip in solvers.slips(item):
                answer = solvers.render(item, solvers.solve(item, entry["prompt"], slip))
                points = score(item, answer)
                if points < (90 if item[3] == "c" else 60):
                    low[answer] = slip, points
            with self.subTest(item=item):
                self.assertGreaterEqual(len(low), 4 if item[2] != "8" else 2, low)   # different wrong answers, not names

    def test_c_items_are_scored_in_many_small_parts(self):
        rng = random.Random(5)
        for item in (i for i in ITEMS if i[3] == "c"):
            seen, first = set(), []
            for _ in range(150):
                obj = json.loads(json.dumps(KEY[item]))
                for step in range(6):
                    obj = mistaken(obj, rng)
                    seen.add(score(item, json.dumps(obj)))
                    if not step:
                        first.append(score(item, json.dumps(obj)))
            with self.subTest(item=item):
                self.assertGreaterEqual(len(seen), 12)
                self.assertGreaterEqual(sorted(first)[len(first) // 2], 80)     # one wrong value costs little

    def test_empty_and_malformed_answers_score_0(self):
        for item in ITEMS:
            good = stored(item)
            for answer in ("", "  \n", "{}", "[]", "null", "I cannot tell.", '{"answer": 1}', good[:-1], good.replace('":', '"', 1),
                           "[" * 5000 + "{", '{"a":' * 3000):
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

    def test_no_text_crashes_the_grader(self):
        rng = random.Random(11)
        bits = ["2月30日", "13/45", "12/11", "{", "}", "[", '"', ":", "盤", "甘藍", "花椰菜", "下午5時", "99:99", "1e999", "NaN", "\n\n", "-", "\0", "，",
                "Infinity", "²", "٣盤", "０月０日"]
        for item in ITEMS:
            good = stored(item)
            for _ in range(60):
                at = rng.randrange(len(good))
                answer = good[:at] + "".join(rng.choices(bits, k=rng.randrange(1, 6))) + good[at + rng.randrange(0, 9):]
                self.assertTrue(0 <= score(item, answer) <= 100)
            for value in (float("inf"), float("nan"), 10 ** 400, None, [], {}, [[]], {"a": [1]}, "2026-02-30", True):
                for name in KEY[item]:
                    if value != KEY[item][name]:
                        self.assertLess(score(item, written(item, dict(KEY[item], **{name: value}))), 100)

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

    def test_other_best_schedules_of_the_harder_night_score_100(self):
        for start, want in (("02:05", 100), ("02:10", 100), ("02:15", 88)):       # 02:15 overlaps DM on the link
            plan = dict(KEY["X05c"]["schedule"], SP=start)
            with self.subTest(SP=start):
                self.assertEqual(score("X05c", json.dumps(dict(KEY["X05c"], schedule=plan))), want)

    def test_schedule_check_of_the_harder_night_agrees_with_the_solver(self):
        state = solvers_c.night(ITEMS["X05c"]["prompt"])
        self.assertEqual(state["minutes"], hard_items.NIGHT)
        best = {k: solvers.hhmm(v) for k, v in KEY["X05c"]["schedule"].items()}
        domains, allowed, _ = solvers_c.table(state, 360)
        rng, accepted = random.Random(8), 0
        for _ in range(6000):
            plan = {k: v + rng.choice((0,) * 9 + (-5, 5, 10, -20)) for k, v in best.items()}
            mark = {k: (v - 60) // 5 for k, v in plan.items()}
            good = min(mark.values()) >= 0 and all(domains[k] >> m & 1 for k, m in mark.items()) and all(
                masks[mark[a]] >> mark[b] & 1 for (a, b), masks in allowed.items())
            shown = {k: solvers_c.show(v) for k, v in plan.items()}
            self.assertEqual(hard_items.night_finish(shown) is not None, bool(good), shown)
            accepted += bool(good)
        self.assertGreater(accepted, 20)

    def test_good_notices_in_ordinary_wordings_score_100(self):
        for item, group in (("X08a", notices.GOOD_A), ("X08b", notices.GOOD_B)):
            for name, prose in group.items():
                with self.subTest(item=item, name=name):
                    result = hard_items.grade(item, prose + "\n\n" + json.dumps(KEY[item], ensure_ascii=False))
                    self.assertEqual(result["score"], 100, result)

    def test_notices_that_contradict_the_facts_fail(self):
        for item, group in (("X08a", notices.BAD_A), ("X08b", notices.BAD_B)):
            for name, prose in group.items():
                with self.subTest(item=item, name=name):
                    result = hard_items.grade(item, prose + "\n\n" + json.dumps(KEY[item], ensure_ascii=False))
                    self.assertLess(result["score"], 90, result)
                    self.assertFalse(result["pass"])

    def test_any_wrong_fact_in_any_wording_fails(self):
        for name, prose in notices.GOOD_A.items():
            for fact, bad in notices.spoiled(prose):
                if bad != prose:
                    with self.subTest(name=name, fact=fact):
                        self.assertLess(score("X08a", bad + "\n\n" + json.dumps(KEY["X08a"], ensure_ascii=False)), 90, bad)

    def test_notice_rules_are_graded_separately(self):
        good = stored("X08a")
        cases = {
            ("writing_rules",): (
                good.replace("很抱歉", "請見諒"), good.replace("方不方便收貨", "您方不方便收貨"), good.replace("謝謝。", "謝謝！"),
                good.replace("這次沒辦法", "因為發芽率不佳，這次沒辦法"), good.replace("如果卸貨地點有要注意的地方，也請", "請" * 120)),
            ("notice_quantities", "nothing_contradicted"): (good.replace("花椰菜苗 32 盤", "花椰菜苗 31 盤", 1),),
            ("notice_delivery", "nothing_contradicted"): (good.replace("（五）", "（四）"),),
            ("nothing_contradicted",): (good.replace("貴場好，", "貴場好，原訂 12月9日，"),),
        }
        for names, answers in cases.items():
            for case, answer in enumerate(answers):
                with self.subTest(components=names, case=case):
                    self.assertNotEqual(answer, good)
                    points = hard_items.grade("X08a", answer)["sub_scores"]
                    full = hard_items.grade("X08a", good)["sub_scores"]
                    self.assertEqual(tuple(k for k in full if points[k] < full[k]), names)
                    self.assertLess(sum(points.values()), 90)

    def test_prompts_state_the_reviewed_rules(self):
        for number, variants, sentence in (
                ("X01", "abc", "of the attempt that failed, counted from the finish call."),
                ("X01", "ab", "Until that call an expired job stays running in the stored state."),
                ("X01", "c", "In the stored state the job stays running until the next claim call."),
                ("X01", "c", "the highest rank (the largest number)"),
                ("X01", "c", "stays as the printed code writes it, also old expires values."),
                ("X03", "abc", "Any node may renew or release a token, not only the node that acquired it."),
                ("X04", "abc", "A move to the bench where the lot already is succeeds and changes nothing."),
                ("X05", "c", "UM may start in the same minute in which UN ends."),
                ("X06", "abc", "Smallest means the smallest number of faults.")):
            for variant in variants:
                self.assertIn(sentence, ITEMS[number + variant]["prompt"])
        for item in ("X04a", "X04b"):
            self.assertIn("the new lot that a split itself creates is exempt", ITEMS[item]["prompt"])
        for item in ("X08a", "X08b"):
            self.assertIn("空白和後面附的 JSON 不算", ITEMS[item]["prompt"])
            self.assertIn("不評文筆好壞", ITEMS[item]["prompt"])
        self.assertIn("第一次就要收滿這個上限", ITEMS["X08b"]["prompt"])
        self.assertIn("not taste", (BASE / "README.md").read_text(encoding="utf-8"))

    def test_prompts_name_no_vendor_and_no_real_address(self):
        for item, entry in ITEMS.items():
            with self.subTest(item=item):
                self.assertNotRegex(entry["prompt"], r"(?i)claude|anthropic|openai|gpt|codex|gemini|google|grok|omnilane|\w@[\w-]+\.\w|https?://")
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
        self.assertEqual((rc, report["provider_invoked"], report["estimated_real_requests_per_vendor"]), (0, False, 23))
        self.assertLessEqual({"checkers/hard_items.py", "checkers/hard_items_key.py", "checkers/hard_notice.py",
                              "checkers/tw_usage.py", "fixtures/x03a.log", "fixtures/x03b.log", "fixtures/x03c.log", SUITE.name}, report["suite_files"].keys())

    def dry_run(self, *extra):
        args = ws.parse_args(["--suite", str(SUITE), "--vendor", "codex", *extra])
        with patch.object(ws, "plan_item", return_value=({}, "")):
            report, _ = ws.execute(args)
        return report, [r["id"] for r in report["vendors"][0]["results"]]

    def test_a_limit_never_splits_a_pair(self):
        for cap in range(2, 24):
            report, ids = self.dry_run("--max-items-per-vendor", str(cap))
            with self.subTest(cap=cap):
                self.assertTrue(cap - 1 <= len(ids) <= cap)
                self.assertEqual({i[:3] for i in ids if i[3] == "a"}, {i[:3] for i in ids if i[3] == "b"})
                self.assertEqual("limit_note" in report, len(ids) < cap)
                self.assertEqual(report["estimated_real_requests_per_vendor"], len(ids))
        self.assertIn("rounded down to 8", self.dry_run("--max-items-per-vendor", "9")[0]["limit_note"])

    def test_half_a_pair_is_refused(self):
        with self.assertRaisesRegex(ws.SuiteError, "would split X01a and X01b"):
            self.dry_run("--max-items-per-vendor", "1")
        with self.assertRaisesRegex(ws.SuiteError, "X03b only runs together with X03a"):
            self.dry_run("--item", "X03b")
        self.assertEqual(self.dry_run("--item", "X03b", "--item", "X03a", "--item", "X02c")[1], ["X03a", "X03b", "X02c"])

    def test_summary_shows_raw_scores(self):
        records = [dict(id="X04a", status="passed", score=100, sub_scores={"a": 50, "b": 50}),
                   dict(id="X04b", status="passed", score=93, sub_scores={"a": 43, "b": 50}),
                   dict(id="X04b", status="failed", score=50, sub_scores={"a": 0, "b": 50}),
                   dict(id="X01c", status="timeout")]
        summary = ws.summarize(records)
        self.assertEqual((summary["passed"], summary["not_scored"]), (2, 1))
        self.assertEqual((summary["mean_score"], summary["mean_score_over"], summary["exactly_100"]), (81.0, 3, 1))
        self.assertEqual(summary["component_scores"], {"X04a": {"a": 50, "b": 50}, "X04b": {"a": 21.5, "b": 50}})
        self.assertEqual(summary["unscored"], ["X01c"])
        self.assertNotIn("mean_score", ws.summarize([dict(id="alpha", status="passed")]))
        record = dict(lane="x", status="passed", max_output_tokens=1, repeat=1)
        vendor = dict(vendor="v", estimated_real_requests=4, answer_token_budget=4, results=[dict(record, id="X04a")],
                      summary=dict(summary, per_item=ws.per_item_counts(records)))
        shown = io.StringIO()
        with redirect_stdout(shown):
            ws.print_human(dict(mode="run", provider_invoked=True, items_per_vendor=3, repeats=1, vendors=[vendor]))
        self.assertIn("mean raw score 81 over 3 scored, exactly 100: 1, unscored: X01c", shown.getvalue())
        self.assertIn("components X04b: a 21.5, b 50", shown.getvalue())
        self.assertIn("passed 2/4 (not scored 1)", shown.getvalue())


if __name__ == "__main__":
    unittest.main()
