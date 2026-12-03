"""Regresiones de persistencia sin Pygame ni datos personales."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src.persistence import atomic_save, merge_records, recover_records, record

class Records(unittest.TestCase):
    def test_recovery(self):
        self.assertEqual(recover_records([], [{'completed': True, 'elapsed': 12.345, 'deaths': 1}]), [record(12.345, 1)])
    def test_idempotent(self):
        r = record(10, 0)
        self.assertEqual(merge_records([r], r, r), [r])
    def test_incomplete(self):
        self.assertEqual(recover_records([], [{'completed': False, 'elapsed': 10, 'deaths': 0}]), [])
    def test_snapshot(self):
        r = record(10, 0)
        self.assertEqual(recover_records([], [{'completed': True, 'elapsed': 99, 'deaths': 2, 'victory_record': r}]), [r])
    def test_invalid(self):
        self.assertEqual(merge_records([None, {}, {'time': float('nan'), 'deaths': 0}, {'time': 1, 'deaths': -1}]), [])
    def test_top_ten(self):
        self.assertEqual(merge_records([record(i, 0) for i in range(20, 0, -1)]), [record(i, 0) for i in range(1, 11)])
    def test_restart(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'records.json'; atomic_save(p, [record(10, 0)])
            self.assertEqual(json.loads(p.read_text()), [record(10, 0)])
    def test_failed_replace(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'records.json'; atomic_save(p, [record(10, 0)])
            with patch('src.persistence.os.replace', side_effect=OSError('simulated')):
                with self.assertRaises(OSError): atomic_save(p, [])
            self.assertEqual(json.loads(p.read_text()), [record(10, 0)])
            self.assertEqual(list(Path(d).iterdir()), [p])
    def test_test_mode_snapshot(self):
        self.assertEqual(recover_records([], [{'completed': True, 'victory_record': None, 'elapsed': 10, 'deaths': 0}]), [])
