import unittest

from ropewalk.lay import LayError, LaySpec, accepts, compile_lay, parse_diagram


class ParseDiagramTests(unittest.TestCase):
    def test_fixed_and_range(self):
        self.assertEqual(
            parse_diagram("S:3-5/Z:2/S:1"),
            [("S", 3, 5), ("Z", 2, 2), ("S", 1, 1)],
        )

    def test_rejects_empty(self):
        with self.assertRaises(LayError):
            parse_diagram("")
        with self.assertRaises(LayError):
            parse_diagram("   ")

    def test_rejects_bad_segment(self):
        with self.assertRaises(LayError):
            parse_diagram("Q:3")
        with self.assertRaises(LayError):
            parse_diagram("S:5-2")
        with self.assertRaises(LayError):
            parse_diagram("S:0")


class MatcherTests(unittest.TestCase):
    def test_accepts_in_range(self):
        matcher = compile_lay("S:3-5/Z:2/S:1-3")
        self.assertTrue(matcher.accepts(["S4", "Z2", "S2"]))
        self.assertTrue(matcher.accepts(["S3", "Z2", "S1"]))
        self.assertTrue(matcher.accepts(["S5", "Z2", "S3"]))

    def test_rejects_out_of_range_and_wrong_length(self):
        matcher = compile_lay("S:3-5/Z:2")
        self.assertFalse(matcher.accepts(["S2", "Z2"]))
        self.assertFalse(matcher.accepts(["S4", "Z3"]))
        self.assertFalse(matcher.accepts(["S4"]))
        self.assertFalse(matcher.accepts(["S4", "Z2", "S1"]))
        self.assertFalse(matcher.accepts(["Z4", "Z2"]))

    def test_accepts_helper_matches_compiled(self):
        diagram = "S:2-4/Z:1-2"
        sequence = ["S3", "Z1"]
        self.assertEqual(
            accepts(diagram, sequence),
            compile_lay(diagram).accepts(sequence),
        )

    def test_spec_exposes_matcher(self):
        spec = LaySpec("hawser", "S:3/Z:3/S:3")
        self.assertEqual(spec.name, "hawser")
        self.assertTrue(spec.matcher.accepts(["S3", "Z3", "S3"]))
        self.assertFalse(spec.matcher.accepts(["S3", "Z2", "S3"]))

    def test_bad_sequence_token(self):
        matcher = compile_lay("S:3")
        with self.assertRaises(LayError):
            matcher.accepts(["Q3"])


if __name__ == "__main__":
    unittest.main()
