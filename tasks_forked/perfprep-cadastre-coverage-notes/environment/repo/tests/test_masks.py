import unittest

from cadastre import masks


class SegmentTokens(unittest.TestCase):
    def test_literal(self):
        self.assertTrue(masks.matches("R4-118-07-N", "R4-118-07-N"))
        self.assertFalse(masks.matches("R4-118-07-N", "R4-118-07-S"))

    def test_digit_token(self):
        self.assertTrue(masks.matches("R4-1##-07-N", "R4-118-07-N"))
        self.assertFalse(masks.matches("R4-1##-07-N", "R4-1X8-07-N"))

    def test_alnum_token(self):
        self.assertTrue(masks.matches("R?-118-07-N", "R4-118-07-N"))
        self.assertFalse(masks.matches("R?-118-07-N", "R-118-07-N"))

    def test_run_token(self):
        self.assertTrue(masks.matches("R4-*-07-N", "R4-118-07-N"))
        self.assertTrue(masks.matches("R4-1*8-07-N", "R4-118-07-N"))
        self.assertTrue(masks.matches("R4-*-07-N", "R4--07-N"))

    def test_alternation(self):
        self.assertTrue(masks.matches("R4-118-07-{N,S}", "R4-118-07-S"))
        self.assertFalse(masks.matches("R4-118-07-{N,S}", "R4-118-07-E"))

    def test_segment_count_matters(self):
        self.assertFalse(masks.matches("R4-118-07-N", "R4-118-07"))
        self.assertFalse(masks.matches("R4-118-07-N", "R4-118-07-N-2"))


class BadExpressions(unittest.TestCase):
    def test_empty(self):
        with self.assertRaises(masks.MaskError):
            masks.build_mask("")

    def test_empty_segment(self):
        with self.assertRaises(masks.MaskError):
            masks.build_mask("R4--07")

    def test_unterminated_brace(self):
        with self.assertRaises(masks.MaskError):
            masks.build_mask("R4-{N,S")


class Tracing(unittest.TestCase):
    def test_covered(self):
        mask = masks.build_mask("R4-1##-*-{N,S}")
        trace = mask.trace("R4-118-07-N")
        self.assertTrue(trace.covered)
        self.assertEqual(masks.format_trace(trace), "R4-118-07-N: covered")

    def test_first_failing_segment(self):
        mask = masks.build_mask("R4-1##-07-N")
        trace = mask.trace("R4-2X8-07-N")
        self.assertFalse(trace.covered)
        self.assertEqual(trace.segment, 1)
        self.assertEqual(trace.label, "block")
        self.assertEqual(
            masks.format_trace(trace),
            "R4-2X8-07-N: block segment '2X8' does not satisfy '1##'",
        )

    def test_closest_variant_wins(self):
        mask = masks.build_mask("R4-{118,220}-07-N")
        trace = mask.trace("R4-118-07-S")
        self.assertEqual(trace.segment, 3)
        self.assertEqual(trace.label, "suffix")

    def test_missing_segment(self):
        mask = masks.build_mask("R4-118-07-N")
        self.assertEqual(
            masks.format_trace(mask.trace("R4-118-07")),
            "R4-118-07: suffix segment is missing, expected 'N'",
        )

    def test_extra_segment(self):
        mask = masks.build_mask("R4-118-07")
        self.assertEqual(
            masks.format_trace(mask.trace("R4-118-07-N")),
            "R4-118-07-N: unexpected suffix segment 'N'",
        )

    def test_explain_matches_format_trace(self):
        pattern = "R4-1##-*-{N,S}"
        for code in ("R4-118-07-N", "R4-118-07-E", "R9-118-07-N"):
            self.assertEqual(
                masks.explain(pattern, code),
                masks.format_trace(masks.build_mask(pattern).trace(code)),
            )


if __name__ == "__main__":
    unittest.main()
