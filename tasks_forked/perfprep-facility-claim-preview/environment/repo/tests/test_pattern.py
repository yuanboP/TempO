import unittest

from zonecast import pattern


class SegmentTests(unittest.TestCase):
    def test_splits_and_strips(self):
        self.assertEqual(pattern.segments("/north/riser-3/"), ["north", "riser-3"])
        self.assertEqual(pattern.segments(""), [])


class CompileTests(unittest.TestCase):
    def test_literal_pattern(self):
        matcher = pattern.compile_pattern("north/riser-3/valve")
        self.assertEqual(matcher.match("north/riser-3/valve"), {})
        self.assertIsNone(matcher.match("north/riser-4/valve"))

    def test_named_segment_captures(self):
        matcher = pattern.compile_pattern("north/:riser/valve/:point")
        self.assertEqual(
            matcher.match("north/riser-3/valve/07"),
            {"riser": "riser-3", "point": "07"},
        )
        self.assertEqual(matcher.params, ("riser", "point"))

    def test_star_claims_one_segment_only(self):
        matcher = pattern.compile_pattern("north/*/valve")
        self.assertEqual(matcher.match("north/riser-3/valve"), {})
        self.assertIsNone(matcher.match("north/riser-3/spur/valve"))

    def test_double_star_claims_the_tail(self):
        matcher = pattern.compile_pattern("north/**")
        self.assertEqual(matcher.match("north"), {})
        self.assertEqual(matcher.match("north/riser-3/valve/07"), {})
        self.assertIsNone(matcher.match("south/riser-3"))

    def test_weight_favours_literals(self):
        self.assertGreater(
            pattern.compile_pattern("north/riser-3").weight,
            pattern.compile_pattern("north/:riser").weight,
        )
        self.assertGreater(
            pattern.compile_pattern("north/:riser").weight,
            pattern.compile_pattern("north/*").weight,
        )

    def test_rejects_bad_patterns(self):
        for bad in ["", "/", "north/**/valve", "north/:", "north/:r/:r", "north/ri ser"]:
            with self.assertRaises(pattern.PatternError):
                pattern.compile_pattern(bad)

    def test_is_pattern(self):
        self.assertTrue(pattern.is_pattern("north/:riser"))
        self.assertFalse(pattern.is_pattern("north/**/valve"))


class CaptureTests(unittest.TestCase):
    def test_capture_returns_params(self):
        self.assertEqual(
            pattern.capture("north/:riser/valve", "north/riser-3/valve"),
            {"riser": "riser-3"},
        )

    def test_capture_returns_none(self):
        self.assertIsNone(pattern.capture("north/:riser/valve", "south/riser-3/valve"))


if __name__ == "__main__":
    unittest.main()
