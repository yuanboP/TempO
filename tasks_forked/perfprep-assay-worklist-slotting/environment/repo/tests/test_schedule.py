import unittest

from assaylab.bench import Bench
from assaylab.samples import Sample, by_matrix, parse_samples
from assaylab.schedule import busiest_instrument, estimated_minutes, reagents_needed


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.bench = Bench()
        self.samples = parse_samples(
            [
                {"sample_id": "A", "instrument": "UV-401", "priority": 1},
                {"sample_id": "B", "instrument": "GC-330", "matrix": "solvent"},
                {"sample_id": "C", "instrument": "GC-330", "matrix": "solvent"},
            ]
        )

    def test_minutes_add_up(self):
        self.assertEqual(estimated_minutes(self.bench, self.samples), round(560 / 60000.0, 4))

    def test_reagents_are_merged_and_sorted(self):
        self.assertEqual(reagents_needed(self.bench, self.samples), ["blank", "helium", "methanol"])

    def test_busiest_instrument(self):
        self.assertEqual(busiest_instrument(self.bench, self.samples), "GC-330")

    def test_busiest_of_nothing(self):
        self.assertIsNone(busiest_instrument(self.bench, []))

    def test_parse_defaults(self):
        parsed = parse_samples(["Z,UV-401,aqueous"])
        self.assertEqual(parsed[0], Sample("Z", "UV-401", "aqueous", 0))

    def test_by_matrix(self):
        self.assertEqual([s.sample_id for s in by_matrix(self.samples, "solvent")], ["B", "C"])


if __name__ == "__main__":
    unittest.main()
