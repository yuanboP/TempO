import unittest

from waledock.binding import bind_circular
from waledock.fixtures import dry_circular, week_circular
from waledock.types import UnknownPound


class BindCircularTests(unittest.TestCase):
    def test_posts_cover_every_pound(self):
        book = bind_circular(week_circular())
        self.assertEqual(set(book.posts), {"upper", "lower", "sidearm"})
        self.assertEqual(book.circular_id, "circ-w14")
        self.assertEqual(book.chamber_beam, 4.25)

    def test_sill_uses_minimum_unfolded_mark(self):
        book = bind_circular(week_circular())
        # upper: lowest raw mark is 7.05 (U-west @ 1800) + datum 0.15 + notch 0.10 = 7.30
        self.assertAlmostEqual(book.post("upper").water, 7.30, places=6)
        # lower: lowest raw mark is 5.70 (L-tail @ 7200) + datum 0.05 + notch 0.05 = 5.80
        self.assertAlmostEqual(book.post("lower").water, 5.80, places=6)
        # sidearm: lowest raw mark is 7.80 + datum 0.20 + notch 0.00 = 8.00
        self.assertAlmostEqual(book.post("sidearm").water, 8.00, places=6)

    def test_unfold_produces_interval_samples(self):
        book = bind_circular(week_circular())
        # horizon 10080 / interval 15 + 1 = 673 samples per gauge
        self.assertEqual(book.post("upper").n_samples, 673 * 2)
        self.assertEqual(book.post("lower").n_samples, 673 * 2)
        self.assertEqual(book.post("sidearm").n_samples, 673)

    def test_dry_circular_lowers_sills(self):
        wet = bind_circular(week_circular())
        dry = bind_circular(dry_circular())
        self.assertLess(dry.post("upper").water, wet.post("upper").water)
        self.assertAlmostEqual(
            dry.post("upper").water,
            wet.post("upper").water - 1.90,
            places=6,
        )

    def test_unknown_pound(self):
        book = bind_circular(week_circular())
        with self.assertRaises(UnknownPound):
            book.post("missing")


if __name__ == "__main__":
    unittest.main()
