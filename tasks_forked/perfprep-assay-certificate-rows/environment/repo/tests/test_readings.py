import unittest

from assaylab.layout import UnknownChannel
from assaylab.readings import parse_batch, restrict
from tests.fixtures import demo_layout


class ParseBatchTests(unittest.TestCase):
    def setUp(self):
        self.layout = demo_layout()

    def test_records_are_positioned(self):
        readings = parse_batch(
            self.layout,
            [{"sample": "A1", "gold": 1.25, "Cu_ppm": 4200, "As_ppm": 17.4}],
        )
        self.assertEqual(readings[0].sample_id, "A1")
        self.assertEqual(readings[0].value_at(0), 1.25)
        self.assertEqual(readings[0].value_at(2), 4200)
        self.assertIsNone(readings[0].value_at(1))

    def test_unknown_key(self):
        with self.assertRaises(UnknownChannel):
            parse_batch(self.layout, [{"sample": "A1", "Xx_ppm": 1}])

    def test_restrict(self):
        readings = parse_batch(
            self.layout, [{"sample": "A1", "gold": 1.0, "S_pct": 3.5}]
        )
        narrowed, trimmed = restrict(self.layout, readings, ["S_pct", "Au_gpt"])
        self.assertEqual(narrowed.codes(), ["S_pct", "Au_gpt"])
        self.assertEqual(trimmed[0].values, (3.5, 1.0))


if __name__ == "__main__":
    unittest.main()
