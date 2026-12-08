import unittest

from granary.envelope import build_envelope, envelope_for, band_of, lot_band, forget
from granary.spec import spec_from_rows
from granary.lots import Lot


ROWS = [
    ("mill", 62.0, 68.0),
    ("feed", 50.0, 58.0),
    ("seed", 68.0, 74.0),
    ("tail", 40.0, 52.0),
]


class EnvelopeTests(unittest.TestCase):
    def setUp(self):
        forget()
        self.spec = spec_from_rows("winter", 3, ROWS, floor=44.0)

    def test_spans_are_ordered_and_disjoint(self):
        env = build_envelope(self.spec)
        lows = [s[1] for s in env.spans]
        self.assertEqual(lows, sorted(lows))
        for left, right in zip(env.spans, env.spans[1:]):
            self.assertLessEqual(left[2], right[1])

    def test_floor_clips_the_first_span(self):
        env = build_envelope(self.spec)
        self.assertEqual(env.spans[0][1], 44.0)

    def test_overlap_is_taken_by_the_lower_band(self):
        env = build_envelope(self.spec)
        self.assertEqual(band_of(env, 51.0), "tail")
        self.assertEqual(band_of(env, 53.0), "feed")

    def test_gaps_report_none(self):
        env = build_envelope(self.spec)
        self.assertIsNone(band_of(env, 60.0))
        self.assertIsNone(band_of(env, 99.0))

    def test_envelope_for_is_stable(self):
        first = envelope_for(self.spec)
        second = envelope_for(self.spec)
        self.assertIs(first, second)
        self.assertEqual(first.spans, build_envelope(self.spec).spans)

    def test_lot_band_matches_band_of(self):
        lot = Lot("L1", 63.5, 12.0, 900.0)
        self.assertEqual(lot_band(self.spec, lot), "mill")


if __name__ == "__main__":
    unittest.main()
