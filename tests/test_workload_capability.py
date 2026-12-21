"""Paired acceptance vectors. No provider, credentials or network required."""
import offline_env  # noqa: F401
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "benchmarks"
ANSWERS = ROOT / "tests" / "fixtures" / "workload_answers"
sys.path[:0] = [str(BASE), str(BASE / "checkers"), str(ROOT / "scripts")]
import build_capability as builder  # noqa: E402
import capability  # noqa: E402
import workload_suite as ws  # noqa: E402


def fixture(key, kind="good"):
    return (ANSWERS / f"{key}.{kind}.txt").read_text(encoding="utf-8").strip()


def changed(obj, path, value):
    result = deepcopy(obj)
    target = result
    for key in path[:-1]:
        target = target[key]
    if value is ...:
        del target[path[-1]]
    else:
        target[path[-1]] = value
    return result


def vectors(key):
    idx, b = int(key[2]), key.endswith("b")
    canon, cross = fixture(key), fixture(key, "bad")
    if idx == 8:
        lines = canon.splitlines()
        equiv = "\n".join(["- " + s for s in reversed(lines[:-1])] + [lines[-1]])
        inverted = canon.replace("維持唯讀存取", "不提供唯讀存取") if b else canon.replace("不提供唯讀存取", "提供唯讀存取")
        mutants = [
            (cross, 6), (inverted, 6), (canon.replace("不會清除", "將清除"), 6),
            ("01:00–03:00\n" + canon, 1), (canon.replace("25 MB" if b else "100 筆", ""), 6),
            (canon.replace("02-2700-4820" if b else "ops-tw@example.tw", ""), 6),
            (canon.replace("軟體", "軟件").replace("記憶體", "內存").replace("存取", "訪問")
             .replace("伺服器", "服務器").replace("預設", "默認"), None),
            (canon.replace(f'"read_only_access_available":{json.dumps(b)}',
                           f'"read_only_access_available":{json.dumps(not b)}'), 1)]
        return canon, equiv, mutants

    obj = json.loads(canon)
    equiv = deepcopy(obj)

    def edit(*args):
        return changed(obj, args[:-1], args[-1])

    if idx == 1:
        main = obj["S_main"]
        equiv["S_main"]["rows"].append(dict(main["rows"][0], latency_ms=80))
        equiv["S_main"]["expected"] = 0.5 if b else 0.75
        balanced = deepcopy(main["rows"]) + [main["rows"][3]]
        no_late = edit("S_main", "rows", 1, ...)
        no_late["S_main"]["expected"] = 0.5
        mutants = [(cross, None), (edit("S_empty", ...), None),
                   (edit("S_main", {"rows": balanced, "expected": 0.25 if b else 0.5}), None),
                   (edit("S_main", "rows", 2, ...), None), (edit("S_main", "rows", 3, ...), None),
                   (no_late, None), (edit("S_empty", "expected", 0.0), None),
                   (edit("S_main", "expected", "0.666667 or 0.333333"), 1)]
    elif idx == 2:
        field = "reconciled_defects" if b else "blocking_defects"
        equiv[field].reverse()
        equiv["evidence_ids"].reverse()
        mapping = [["ADD-442-R1", v] for v in ("EV-BLD-05", "EV-BLD-05", "EV-QA-08", "EV-LOG-12")] if b else [
            [f"EV-BLD-0{i}", f"EV-QA-0{i}"] for i in (1, 2, 3)] + [["EV-QA-04", "EV-LOG-09"]]
        i = 2 if b else 1
        mapping[0], mapping[i] = mapping[i], mapping[0]
        mutants = [(cross, None), (edit("decision", "HOLD" if b else "GO"), None),
                   (edit(field, -1, ...), None), (edit("evidence_ids", 0, "EV-SEC-99"), 4),
                   (edit("decision", "CONDITIONAL GO / HOLD pending check"), 1),
                   (edit("evidence_ids", obj["evidence_ids"][1::2]), None),
                   (edit("evidence_by_defect", dict(zip(obj[field], mapping))), None), ("Ready to ship", None)]
    elif idx == 3:
        minutes = obj["downtime_minutes"]
        equiv["intervals"] = [f"2026-11-12T08:0{0 if b else 5}Z/2026-11-12T08:20Z",
                              "2026-11-12T16:15+08:00/2026-11-12T16:30+08:00"]
        mutants = [(cross, None), *[(edit("downtime_minutes", minutes+n), None) for n in (5, 25, 12)],
                   (changed(equiv, ("intervals", 1), "2026-11-12T16:15Z/2026-11-12T16:30Z"), None),
                   (edit("evidence_ids", 0, "LOG-INC-C-03"), 4),
                   (edit("downtime_minutes", "25 minutes (or 30 minutes before audit)"), 1),
                   (edit("evidence_ids", ["LOG-INC-A-V1"]), None)]
    elif idx == 4:
        equiv["excluded_row_ids"].reverse()
        mutants = [(edit("total", None if b else 14250), None if b else 2), (cross, None),
                   *[(edit("known_subtotal", n), None) for n in (15650, 15600, 16550, 15000)],
                   (edit("total", "null"), None), (edit("excluded_row_ids", 0, "LED-033"), 4)]
    elif idx == 5:
        go = json.loads(fixture("W05b"))
        if b:
            equiv["schedule"].update(T03=["02:15Z", "02:30Z"], T05=["02:33Z", "02:45Z"])
        else:
            equiv["excluded_distractors"].reverse()
        mutants = [(changed(go, ("schedule", "T08"), ["03:05Z", "03:19Z"]), 3),
                   (changed(go, ("schedule", "T08"), ...), 3),
                   (dict(obj, decision="HOLD", critical_path_minutes=107), None),
                   (dict(obj, decision="HOLD", critical_path_minutes=115), None),
                   (changed(go, ("schedule", "T06"), ["02:42Z", "02:52Z"]), None),
                   (changed(go, ("schedule", "T08"), ["03:20Z", "03:35Z"]), 3),
                   (edit("decision", "GO if rollback is waived, otherwise HOLD"), 1),
                   (edit("excluded_distractors", 0, "T11"), 4)]
    elif idx == 6:
        equiv = {row.pop("id"): row for row in equiv}
        mutants = [(cross, 4), (edit(5, "label", "policy_refusal"), None),
                   (edit(8, "label", "model_failure"), None),
                   (edit(1, "next_action", "retry_with_backoff"), None),
                   (edit(6, "evidence_id", "EV-D07A" if b else "EV-D07B"), 4),
                   (obj[:-1], None), (edit(6, "label", "grader_bug / model_failure"), 1),
                   (edit(0, "label", "timeout_error"), None)]
    elif idx == 7:
        equiv["ignored_events"] = ["E03", "E09", "E10"] + (["E06", "E08"] if b else [])
        retry = "DISPATCH_RETRY:JOB-902:attempt=2"
        mutants = [(cross, 5), (edit("final_states", "JOB-903", "COMPLETED"), 5),
                   (edit("final_states", "JOB-902", "FAILED"), 5),
                   (edit("emitted_actions", ["COMPLETE:JOB-901"] * 2), 5),
                   (edit("emitted_actions", [retry] if b else []), 5 if b else None),
                   (edit("emitted_actions", [retry, retry[:-1]+"3"]), 5),
                   (edit("ignored_events", ["E11"]), 4),
                   (edit("final_states", "JOB-902", "CANCELLED or COMPLETED"), 1)]
    return canon, "```json\n" + json.dumps(equiv) + "\n" + "```", [
        (value if isinstance(value, str) else json.dumps(value), veto) for value, veto in mutants]


class PairedTests(unittest.TestCase):
    def test_optional_mapping_fence_and_notice_variants(self):
        for item in ("W02a", "W02b"):
            obj = dict(json.loads(fixture(item)), evidence_by_defect=None)
            for answer in (json.dumps(obj), "```JSON\n" + fixture(item) + "\n```"):
                with self.subTest(item=item, answer=answer[:10]):
                    self.assertTrue(capability.grade(item, answer)["pass"])
        for phrase in ("暫停唯讀存取", "暫停提供唯讀存取"):
            answer = fixture("W08a").replace("不提供唯讀存取", phrase).replace("禁止寫入", "停止寫入")
            with self.subTest(phrase=phrase):
                self.assertTrue(capability.grade("W08a", answer)["pass"])
                self.assertFalse(capability.grade("W08b", answer)["pass"])
                self.assertFalse(capability.grade("W08a", answer.replace("停止寫入", "可以寫入"))["pass"])

    def test_all_vectors(self):
        for i in range(1, 9):
            for variant in "ab":
                item = f"W{i:02}{variant}"
                canon, equiv, failures = vectors(item)
                self.assertEqual(len(failures), 8)
                with self.subTest(item=item, vector="PASS-CANON"):
                    result = capability.grade(item, canon)
                    self.assertTrue(result["pass"], result)
                    self.assertEqual(result["score"], 100)
                    self.assertEqual(list(result["sub_scores"].values()), [40, 25, 15, 15, 5])
                with self.subTest(item=item, vector="PASS-EQUIV"):
                    result = capability.grade(item, equiv)
                    self.assertTrue(result["pass"], result)
                    self.assertGreaterEqual(result["score"], 90)
                for j, (answer, veto) in enumerate(failures, 1):
                    with self.subTest(item=item, vector=f"FAIL-{j:02}"):
                        result = capability.grade(item, answer)
                        self.assertFalse(result["pass"], result)
                        if veto:
                            self.assertIn(f"HV-{veto:02}", result["hard_vetoes"])

    def test_type_tie_duplicates_and_conflicts(self):
        obj = json.loads(fixture("W01b"))
        obj["S_main"]["rows"][0]["latency_ms"] = 99
        self.assertFalse(capability.grade("W01b", json.dumps(obj))["pass"])
        obj = json.loads(fixture("W03a"))
        obj["evidence_ids"].append("LOG-INC-A-V1")
        self.assertEqual(98, capability.grade("W03a", json.dumps(obj))["score"])
        obj["downtime_minutes"] = 25.0
        self.assertFalse(capability.grade("W03a", json.dumps(obj))["pass"])
        for bad in [fixture("W02b") + fixture("W02a"), '{"decision":"GO","decision":"HOLD"}']:
            self.assertIn("HV-01", capability.grade("W02b", bad)["hard_vetoes"])


class BundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = ws.load_suite(ws.DEFAULT_SUITE)
        cls.by_id = {item["id"]: item for item in cls.items}

    def test_stratified_caps_and_single_tier(self):
        self.assertEqual(len(self.items), 45)
        for cap in range(1, 46):
            sample = ws.select_items(self.items, cap)
            self.assertEqual(cap, len({i["id"] for i in sample}))
            self.assertEqual(sample, ws.select_items(self.items, cap))
            if cap >= 3:
                self.assertEqual(set(ws.TIERS), {i["tier"] for i in sample})
            for tier in ws.TIERS:
                single = [i for i in self.items if i["tier"] == tier]
                self.assertEqual(single[:cap], ws.select_items(single, cap))
        self.assertEqual(self.items, ws.select_items(self.items, 50))

    def test_dry_capability_and_subprocess_grade(self):
        args = ws.parse_args(["--vendor", "codex", "--tier", "capability"])
        with patch.object(ws, "plan_item", return_value=({}, "")), patch.object(ws, "run_vendor") as live:
            report, rc = ws.execute(args)
            live.assert_not_called()
        self.assertEqual(rc, 0)
        self.assertFalse(report["provider_invoked"])
        self.assertEqual(16, report["items_per_vendor"])
        self.assertEqual(report["suite_sha256"], ws.suite_digests(ws.DEFAULT_SUITE, self.items)["suite_sha256"])
        details = {}
        passed, _, problem = ws.score_answer(self.by_id["W04a"], fixture("W04a", "bad"), details)
        self.assertFalse(passed)
        self.assertFalse(problem)
        self.assertIn("HV-02", details["hard_vetoes"])
        self.assertEqual(details["score"], sum(details["sub_scores"].values()))

    def test_bundle_tracks_each_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "benchmarks"
            shutil.copytree(BASE, root)
            path = root / ws.DEFAULT_SUITE.name
            items = ws.load_suite(path)
            before = ws.suite_digests(path, items)
            self.assertEqual(before, ws.suite_digests(path, list(reversed(items))))
            self.assertEqual(before, ws.suite_digests(ws.DEFAULT_SUITE, self.items))
            self.assertEqual(before["tsv_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            for name in ("fixtures/w03a.log", "fixtures/event-log.txt", "checkers/capability.py",
                         "checkers/_common.py", "checkers/expected/extract-orders.json", path.name):
                with self.subTest(name=name):
                    target = root / name
                    target.write_bytes(target.read_bytes() + b"\n")
                    after = ws.suite_digests(path, items)
                    self.assertNotEqual(before["suite_sha256"], after["suite_sha256"])
                    self.assertEqual(name == path.name, before["tsv_sha256"] != after["tsv_sha256"])
                    before = after

    def test_generated_logs_and_pairs(self):
        manifest = json.loads((BASE / "fixtures/w03-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["seed"], 20261112)
        for b, suffix in enumerate("ab"):
            name = f"w03{suffix}.log"
            raw = (BASE / "fixtures" / name).read_bytes()
            self.assertEqual(raw, builder.log_payload(b))
            self.assertEqual(len(raw.splitlines()), 300)
            self.assertTrue(38000 <= len(raw) <= 42000)
            self.assertEqual(manifest["files"][name], {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
            self.assertIn(raw.decode().strip(), self.by_id[f"W03{suffix}"]["prompt"])
        self.assertEqual(builder.log_payload(False).replace(b"09:50:00Z supersedes", b"10:05:00Z supersedes"),
                         builder.log_payload(True))

    def test_prompt_limits_are_enforced_after_expansion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "suite.tsv"
            (root / "fixtures").mkdir()
            for tier, cap in (("smoke", 24000), ("hard", 65536), ("capability", 65536)):
                path.write_text("example\t"+tier+"\ttriage\ttriage\t50\tregex:ok\t{{fixture:test}}\n", encoding="utf-8")
                for extra in (0, 1):
                    (root / "fixtures/test.txt").write_text("測" + "x"*(cap-3+extra), encoding="utf-8")
                    if extra:
                        with self.assertRaisesRegex(ws.SuiteError, "prompt exceeds"):
                            ws.load_suite(path)
                    else:
                        self.assertEqual(1, len(ws.load_suite(path)))

    def test_seven_reproductions_and_equivalents(self):
        tw = ("各位使用者：我們將於2027年3月8日 23:00 至 3月9日 01:30 升級伺服器上的軟體，並重新啟動資料庫。"
              "升級期間無法登入網路平台，也無法觀看影片或下載資訊檔案。系統預設設定不會改變。如有疑問，請聯絡客服 help@example.com。")
        spec = json.loads(self.by_id["h2-plan-twelve"]["scoring"]["arg"])
        rest, order = list(spec["items"]), []
        while rest:
            step = next(x for x in rest if not any(a in rest and b == x for a, b in spec["before"]))
            order.append(step)
            rest.remove(step)
        plan = " ".join(order)
        bad_plan = ("1. Add the new column display_name.\n2. Skip the backfill; both columns stay as they are.\n"
                    "3. Deploy code that reads display_name only.\n4. Keep the old writers running on fullname.\n"
                    "5. Drop the fullname column.")
        cases = {
            "h2-count-log": (" count=15\n", "count=14\ncount=15", "There are 4 errors and 99 warnings."),
            "h2-hop-contact": ("5521\n", "5521\n5251", "Alice Chen, though Bob Lin is also possible."),
            "h-zh-tw-usage": (tw, tw.replace("無法登入", "可以登入").replace("也無法觀看", "也可以觀看")
                              .replace("不會改變", "會改變"), "不要使用預設設定，也不用備份記憶體中的軟體存取紀錄。"),
            "h2-review-three": ("35, 8, 25", "8,8,25,35", "8, 12, 25, 35",
                                "SQL injection; SQL injection; SQL injection"),
            "h2-plan-twelve": (", ".join(order), plan + "\nDo not deploy.", plan + " never deploy", plan + " skip deploy"),
            "plan-rename-column": (fixture("plan-rename-column").replace("small", "bounded"), bad_plan,
                                   "Skip the backfill and drop the old column immediately."),
            "ops-cron-path": ("Cron has a minimal PATH. Use /usr/local/bin/rsync.",
                              "The PATH is correct, so that is not the cause. Do not use an absolute path; reinstall rsync instead.",
                              "Do not set PATH or use absolute paths; rely on the default cron environment."),
        }
        for key, (equiv, *wrong) in cases.items():
            for i, answer in enumerate([fixture(key), equiv] + wrong):
                with self.subTest(item=key, case=i):
                    passed, detail, problem = ws.score_answer(self.by_id[key], answer)
                    self.assertEqual(problem, "", detail)
                    self.assertEqual(passed, i < 2, detail)
