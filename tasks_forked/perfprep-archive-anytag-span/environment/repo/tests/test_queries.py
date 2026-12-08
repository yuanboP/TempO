import unittest

from fixtures import build

from resonance import (
    admits,
    count_tagged,
    earliest_tagged,
    narrow,
    tagged,
    tagged_at,
    untagged,
)


class NarrowTest(unittest.TestCase):
    def setUp(self):
        self.archive = build()

    def test_narrow_skips_reels_without_the_tag(self):
        self.assertEqual(narrow(self.archive, "owl"), ["r-night"])
        self.assertEqual(
            narrow(self.archive, "bird"), ["r-morning", "r-noon"]
        )
        self.assertEqual(narrow(self.archive, "siren"), [])

    def test_narrow_is_stable(self):
        self.assertEqual(
            narrow(self.archive, "wind"), narrow(self.archive, "wind")
        )

    def test_admits(self):
        self.assertTrue(admits(self.archive.digest("r-noon"), "traffic"))
        self.assertFalse(admits(self.archive.digest("r-noon"), "owl"))


class QueryTest(unittest.TestCase):
    def setUp(self):
        self.archive = build()

    def test_tagged(self):
        self.assertEqual(
            [s.seg_id for s in tagged(self.archive, "bird")],
            ["s1", "s2", "s5"],
        )

    def test_count_tagged(self):
        self.assertEqual(count_tagged(self.archive, "wind"), 2)
        self.assertEqual(count_tagged(self.archive, "siren"), 0)

    def test_earliest_tagged(self):
        self.assertEqual(earliest_tagged(self.archive, "wind").seg_id, "s1")
        self.assertIsNone(earliest_tagged(self.archive, "siren"))

    def test_tagged_at(self):
        self.assertEqual(
            [s.seg_id for s in tagged_at(self.archive, "traffic", 120)], ["s4"]
        )
        self.assertEqual(tagged_at(self.archive, "traffic", 155), [])

    def test_untagged(self):
        self.assertEqual([s.seg_id for s in untagged(self.archive)], ["s3"])


if __name__ == "__main__":
    unittest.main()
