import unittest

from assaykit.bench import Bench
from assaykit.worklist import (
    WorklistError,
    parse_worklist,
    spot_check,
    worklist_stats,
)

ROWS = [
    {"sample_id": "W1", "signal": 0.42},
    {"sample_id": "W2", "signal": 3.10, "matrix": "urine"},
    {"sample_id": "W2", "signal": 9.99},
    {"sample_id": "W3", "signal": 0.00},
]


class ParseTests(unittest.TestCase):
    def test_first_occurrence_wins(self):
        entries = parse_worklist(ROWS)
        self.assertEqual([e.sample_id for e in entries], ["W1", "W2", "W3"])
        self.assertEqual(entries[1].signal, 3.10)

    def test_blank_id_is_rejected(self):
        with self.assertRaises(WorklistError):
            parse_worklist([{"sample_id": "   ", "signal": 1.0}])

    def test_missing_signal_is_rejected(self):
        with self.assertRaises(WorklistError):
            parse_worklist([{"sample_id": "W9"}])

    def test_stats_describe_worklist(self):
        stats = worklist_stats(ROWS)
        self.assertEqual(stats.rows, 4)
        self.assertEqual(stats.entries, 3)
        self.assertEqual(stats.matrices, ("serum", "urine"))


class SpotCheckTests(unittest.TestCase):
    def test_spot_check_reads_leading_entry(self):
        with Bench.open("serum-basic") as bench:
            expected = bench.measure(parse_worklist(ROWS)[0])
        self.assertEqual(spot_check(ROWS, "serum-basic"), expected)

    def test_empty_worklist_has_nothing_to_check(self):
        self.assertIsNone(spot_check([], "serum-basic"))


if __name__ == "__main__":
    unittest.main()
