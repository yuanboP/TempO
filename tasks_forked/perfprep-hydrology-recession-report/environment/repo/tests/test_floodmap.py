
import unittest

from stagewatch import inundation_flags
from stagewatch.floodmap import flooded_gauges
from tests.fixtures import WINDOW, build

THRESHOLDS = {"ashby": 60.0, "brill": 25.0, "corve": 85.0, "elham": 45.0}


class FloodmapTest(unittest.TestCase):
    def test_flags(self):
        _, _, archive = build()
        flags = inundation_flags(archive, ["ashby", "brill", "corve"], WINDOW, THRESHOLDS)
        self.assertEqual(flags, {"ashby": True, "brill": False, "corve": True})

    def test_missing_threshold_is_false(self):
        _, _, archive = build()
        flags = inundation_flags(archive, ["dunmow"], WINDOW, THRESHOLDS)
        self.assertEqual(flags, {"dunmow": False})

    def test_flooded_gauges_keeps_order(self):
        _, link, archive = build()
        flags = inundation_flags(archive, ["corve", "brill", "ashby"], WINDOW, THRESHOLDS)
        self.assertEqual(flooded_gauges(flags), ["corve", "ashby"])
        self.assertEqual(link.traversals, 1)


if __name__ == "__main__":
    unittest.main()
