import unittest

from tests.support import NEWS, lot

from furnish.kitchen import Kitchen
from furnish.shift import replay_grade


class ShiftTests(unittest.TestCase):
    def test_replay_matches_recook(self):
        kitchen = Kitchen()
        kitchen.register_grade("news", NEWS)
        lots = [lot("S1"), lot("S2", moisture=15.5), lot("S3", mill="lake-1")]
        self.assertEqual(
            replay_grade(kitchen, "news", lots),
            kitchen.recook_bin("news", lots),
        )


if __name__ == "__main__":
    unittest.main()
