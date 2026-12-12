import tempfile
import unittest
from datetime import datetime

from iota_live import hourly_activity, record_activity, select_activity


class ActivityTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 12, 17, 15)
        self.ts = int(self.now.timestamp())
        self.row = dict(run_id="a", hotkey="mine", timestamp=self.ts, layer=0,
                        registration_time=100, activation_count=12, throughput=720, is_active=True)

    def test_rank_matches_full_address_and_run_with_ties(self):
        rows = [dict(self.row, hotkey="mine2", activation_count=13),
                dict(self.row, run_id="b", activation_count=50),
                dict(self.row, hotkey="peer"), self.row]
        self.assertEqual(select_activity({"miners": rows}, "a", "mine", self.ts), (self.row, 2, 3))
        for bad in [[], [self.row] * 2, [dict(self.row, timestamp=self.ts-601)],
                    [dict(self.row, activation_count=None)]]:
            with self.assertRaises(ValueError):
                select_activity({"miners": bad}, "a", "mine", self.ts)

    def test_persisted_samples_do_not_mix_nodes_or_repeat_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            record_activity(folder, self.row)
            points = record_activity(folder, self.row)
            self.assertIsNone(hourly_activity(points, self.now)[0][1])
            later = dict(self.row, timestamp=self.ts + 60, activation_count=15)
            self.assertEqual(len(record_activity(folder, dict(later, hotkey="peer"))), 1)
            points = record_activity(folder, later)
            self.assertEqual(hourly_activity(points, self.now)[0][1], 3)

    def test_reset_gap_and_registration_change_are_not_increments(self):
        t = self.ts
        points = [[t-900, 2, 1], [t-240, 15, 1], [t-180, 2, 1], [t-120, 7, 2]]
        self.assertIsNone(hourly_activity(points, self.now)[0][1])
        self.assertEqual(hourly_activity(points + [[t, 7, 2]], self.now)[0][1], 0)
