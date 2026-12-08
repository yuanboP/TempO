import unittest

from loomworks import frames, inspection, library


class ReportTest(unittest.TestCase):
    def setUp(self):
        frames.FRAMES.clear()

    def test_plain_weave_has_no_floats(self):
        report = inspection.float_report(library.plain_weave(ends=8, picks=8))
        self.assertEqual(report["longest_warp_float"], 1)
        self.assertEqual(report["longest_weft_float"], 1)

    def test_twill_floats_are_two(self):
        report = inspection.float_report(library.twill_2_2(ends=8, picks=8))
        self.assertEqual(report["longest_warp_float"], 2)
        self.assertEqual(report["longest_weft_float"], 2)

    def test_selvedges(self):
        report = inspection.selvedge_report(library.plain_weave(ends=8, picks=8))
        self.assertEqual(report["left_up"], 4)
        self.assertEqual(report["right_up"], 4)

    def test_balance(self):
        report = inspection.balance_report(library.twill_2_2(ends=8, picks=8))
        self.assertEqual(report["cells"], 64)
        self.assertTrue(report["balanced"])

    def test_repeat(self):
        report = inspection.repeat_report(library.twill_2_2(ends=8, picks=8))
        self.assertEqual(report["pick_repeat"], 4)
        self.assertEqual(report["repeats"], 2)

    def test_dense_ends(self):
        draft = library.satin_5(ends=10, picks=10)
        marked = inspection.dense_ends(draft, 1)
        self.assertEqual(marked, [end for end in range(10)])
        self.assertEqual(inspection.dense_ends(draft, 10), [])

    def test_reports_leave_the_pool_tidy(self):
        draft = library.herringbone(ends=12, picks=8)
        inspection.dense_ends(draft, 1)
        frame = frames.FRAMES.acquire(draft)
        try:
            self.assertEqual(list(frame.marks), [0] * 12)
        finally:
            frames.FRAMES.release(frame)


if __name__ == "__main__":
    unittest.main()
