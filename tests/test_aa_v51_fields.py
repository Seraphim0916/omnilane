"""Offline AA schema compatibility and the Helium evidence companion."""
import offline_env
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import aa_rebaseline as aa


class FieldCompatibility(unittest.TestCase):
    def test_escaped_v51_and_separate_benchmarks(self):
        row = dict(slug="gemini-test", intelligenceIndex=41, automationBenchPartialScore=None,
                   automationbenchPartialScore=.805, timeToFirstAnswerToken=None,
                   headline=dict(timeToFirstAnswerToken=14.11, outputSpeed=250),
                   omniscienceBreakdown=None, omniscienceHallucinationRate=.158,
                   omniscienceAccuracy=.77, terminalBench41=.581, terminalBenchScience=.3,
                   frontiercode20=.371, cacheHitPrice=.075, capabilities={"engineering": 56},
                   hleDiamond=.61, critptAgenticHard=.62, gdpPdfAllPass=.63)
        parsed = aa.parse_records(json.dumps(json.dumps(row)))["gemini-test"]
        kept = {key: parsed.get(key) for key in aa.KEEP}
        self.assertEqual(kept["timeToFirstAnswerToken"], {"total": 14.11})
        self.assertEqual(kept["automationBenchPartialScore"], .805)
        self.assertEqual(kept["outputSpeed"], 250)
        self.assertEqual(kept["omniscienceBreakdown"], {"hallucinationRate": .158, "accuracy": .77})
        for key in ("terminalBench41", "terminalBenchScience", "frontiercode20", "cacheHitPrice",
                    "capabilities", "hleDiamond", "critptAgenticHard", "gdpPdfAllPass"):
            self.assertEqual(kept[key], row[key])
        for key in ("terminalBench40", "hle", "critpt", "gdpvalNormalized"):
            self.assertIsNone(kept[key])
        for title, value in [("AutomationBench", .805), ("first answer token (s)", 14.11),
                             ("hallucination rate", .158), ("Terminal-Bench 4.1", .581)]:
            for source in (kept, row):
                self.assertEqual(aa.MEASURES[title][0](source), value)
        self.assertIsNone(aa.MEASURES["Terminal-Bench 4.0"][0](kept))

    def test_canonical_wins_after_duplicate_merge_even_when_zero(self):
        old = dict(slug="gpt-test", intelligenceIndex=42, automationBenchPartialScore=0,
                   timeToFirstAnswerToken={"total": 0, "reasoning": 1},
                   omniscienceBreakdown={"hallucinationRate": 0}, terminalBench40=.18)
        other = dict(slug="gpt-test", intelligenceIndex=42, automationbenchPartialScore=.7,
                     headline={"timeToFirstAnswerToken": 7}, terminalBench41=.22,
                     omniscienceHallucinationRate=.4, omniscienceAccuracy=0)
        for order in ([old, other], [other, old]):
            result = aa.parse_records(json.dumps(order))["gpt-test"]
            for key in ("automationBenchPartialScore", "timeToFirstAnswerToken", "terminalBench40"):
                self.assertEqual(result[key], old[key])
            self.assertEqual(result["omniscienceBreakdown"], {"hallucinationRate": 0, "accuracy": 0})
            self.assertEqual(result["terminalBench41"], .22)

    def test_partial_headlines_and_missing_values(self):
        first = dict(slug="grok-test", intelligenceIndex=20, headline={"outputSpeed": 104})
        last = dict(slug="grok-test", intelligenceIndex=20, headline={"timeToFirstAnswerToken": 0})
        record = aa.parse_records(json.dumps([first, last]))["grok-test"]
        self.assertEqual(record["timeToFirstAnswerToken"], {"total": 0})
        self.assertEqual(record["outputSpeed"], 104)
        for title in ("first answer token (s)", "hallucination rate", "AutomationBench"):
            reader = aa.MEASURES[title][0]
            for row in (None, {}, {"headline": False}, {"headline": {"timeToFirstAnswerToken": "?"}}):
                self.assertIsNone(reader(row))

    def test_saved_companion(self):
        def read(day):
            return json.loads((ROOT / f"docs/reports/aa-v5.1-extract-2026-12-{day}.json").read_bytes())
        base, current = read(19), read(21)
        self.assertEqual(base["records"].keys(), current["records"].keys())
        for slug, row in current["records"].items():
            self.assertEqual(row["intelligenceIndex"], base["records"][slug]["intelligenceIndex"])
            if not slug.startswith("gemini-helium"):
                self.assertEqual(row, base["records"][slug])
        for suffix, ttft, automation, hall, tb in (("", 26.19, .852, .181, .616),
                                                  ("-high", 14.11, .805, .158, .581),
                                                  ("-medium", 6.36, .698, .199, .394)):
            row = current["records"]["gemini-helium" + suffix]
            self.assertEqual(round(row["timeToFirstAnswerToken"]["total"], 2), ttft)
            self.assertEqual(round(row["automationBenchPartialScore"], 3), automation)
            self.assertEqual(round(row["omniscienceBreakdown"]["hallucinationRate"], 3), hall)
            self.assertEqual(round(row["terminalBench41"], 3), tb)
            self.assertIsNone(row["terminalBench40"])
