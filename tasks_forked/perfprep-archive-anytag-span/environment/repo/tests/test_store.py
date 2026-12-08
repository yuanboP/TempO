import unittest

from fixtures import build

from resonance import ReelMissing, tag_universe


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.archive = build()

    def test_reel_order_is_ingest_order(self):
        self.assertEqual(
            self.archive.reel_ids(), ["r-morning", "r-noon", "r-night"]
        )

    def test_open_reel_decodes_segments(self):
        segments = self.archive.open_reel("r-noon")
        self.assertEqual([s.seg_id for s in segments], ["s4", "s5"])
        self.assertEqual(segments[0].offset, 150)
        self.assertEqual(segments[1].tags, frozenset({"traffic", "bird"}))

    def test_digest_summarises_tags(self):
        digest = self.archive.digest("r-night")
        self.assertEqual(digest.tags, frozenset({"owl", "wind", "rain"}))
        self.assertEqual(digest.segment_count, 3)

    def test_missing_reel(self):
        with self.assertRaises(ReelMissing):
            self.archive.open_reel("r-nope")

    def test_tag_universe(self):
        self.assertEqual(
            tag_universe(self.archive),
            frozenset({"bird", "wind", "traffic", "owl", "rain"}),
        )

    def test_duplicate_reel_rejected(self):
        with self.assertRaises(ValueError):
            self.archive.add_reel("r-noon", [])

    def test_len(self):
        self.assertEqual(len(self.archive), 3)


if __name__ == "__main__":
    unittest.main()
