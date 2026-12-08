import unittest

from fixtures import build

from resonance import (
    digest_drift,
    duplicate_segment_ids,
    rebuild_digest_tags,
    reel_weight,
    total_duration,
)


class MaintenanceTest(unittest.TestCase):
    def setUp(self):
        self.archive = build()

    def test_total_duration(self):
        self.assertEqual(total_duration(self.archive), 215)

    def test_rebuild_matches_stored_digests(self):
        rebuilt = rebuild_digest_tags(self.archive)
        for reel_id, tags in rebuilt.items():
            self.assertEqual(tags, self.archive.digest(reel_id).tags)

    def test_no_drift(self):
        self.assertEqual(digest_drift(self.archive), [])

    def test_duplicate_segment_ids(self):
        self.assertEqual(duplicate_segment_ids(self.archive), [])
        self.archive.add_reel("r-extra", [("s1", ("bird",), 900, 5)])
        self.assertEqual(duplicate_segment_ids(self.archive), ["s1"])

    def test_reel_weight(self):
        self.assertEqual(reel_weight(self.archive, "r-morning"), 3)


if __name__ == "__main__":
    unittest.main()
