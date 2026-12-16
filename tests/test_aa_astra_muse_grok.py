"""Regression coverage for the 2026-12-13 scoped AA score refresh."""
import offline_env  # Keep tests isolated.
import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ScopedScores(unittest.TestCase):
    def test_observations_and_distinct_efforts(self):
        reg = json.loads((ROOT / 'config/aa-model-policy.json').read_bytes())
        source = reg['snapshot']['source']
        data = (ROOT / source['extract']).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), source['extract_sha256'])
        records = json.loads(data)['scoped_observations']
        self.assertEqual(len(records), 15)
        for model, expected in (
            ('gpt-6.3-astra', dict(low=43, medium=57, high=61, xhigh=62, max=64)),
            ('grok-4.7', dict(xhigh=35, high=35, low=31)),
        ):
            actual = {r['effort']: r['score'] for r in reg['scored_configs'] if r['model'] == model}
            self.assertEqual(actual, expected)
        refs = [r for r in reg['reference_configs'] if r['model'] in ('gpt-6.3-astra','muse-spark-1.3')]
        self.assertEqual({r['effort']: r['score'] for r in refs}, {'max': 37, 'persistent': 63})
        self.assertTrue(all(r['authority_eligible'] is False for r in refs))
        self.assertFalse(any(r['vendor'] == 'muse' or r['model'] == 'grok-4.3' for r in reg['scored_configs']))
        unscored = [r for r in reg['unknown_configs'] if r['model'] in ('grok-4.3','muse-spark-1.3')]
        self.assertEqual(len(unscored), 5)
        self.assertTrue(all(r['score'] is None and r['authority_eligible'] is False for r in unscored))
        for row in reg['scored_configs'] + refs:
            if row.get('aa_slug') in records:
                item = records[row['aa_slug']]
                self.assertEqual(row['score_raw'], round(item['intelligenceIndex'], 2))
                self.assertEqual(row['effort'], item['effort']['slug'])
                self.assertFalse(row['transport_mapping']['runtime_verified'])
