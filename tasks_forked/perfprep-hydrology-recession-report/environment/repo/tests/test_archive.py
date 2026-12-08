
import unittest

from tests.fixtures import WINDOW, build


class ArchiveTest(unittest.TestCase):
    def test_read_many_keeps_request_order(self):
        _, _, archive = build()
        series = archive.read_many(["corve", "ashby"], WINDOW)
        self.assertEqual([s.gauge_id for s in series], ["corve", "ashby"])

    def test_read_many_clips_to_window(self):
        _, _, archive = build()
        series = archive.read_many(["ashby"], (15, 45))[0]
        self.assertEqual(series.minutes(), [15, 30, 45])
        self.assertEqual(series.values(), [62.0, 55.0, 48.0])

    def test_read_returns_one_series(self):
        _, _, archive = build()
        series = archive.read("brill", WINDOW)
        self.assertEqual(series.gauge_id, "brill")
        self.assertEqual(series.peak(), 18.0)

    def test_unknown_gauge_raises(self):
        _, _, archive = build()
        with self.assertRaises(KeyError):
            archive.read_many(["ashby", "nowhere"], WINDOW)


if __name__ == "__main__":
    unittest.main()
