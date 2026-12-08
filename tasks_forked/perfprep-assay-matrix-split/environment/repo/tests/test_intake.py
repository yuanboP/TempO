import unittest

from assaylab import Descriptor, IntakeDesk, IntakeRejected, Sample, bench_summary

from tests.fixtures import bench_sheet


class IntakeTests(unittest.TestCase):
    def test_accepts_known_matrix(self):
        sheet = bench_sheet(8)
        desk = IntakeDesk()
        record = Sample("S9001", Descriptor("plasma", "neat", 1), 2.0)
        self.assertEqual(desk.accept(sheet, record), "matrix/biofluid-direct")
        self.assertEqual(desk.booked(), [("S9001", "matrix/biofluid-direct")])

    def test_rejects_unknown_matrix(self):
        sheet = bench_sheet(8)
        desk = IntakeDesk()
        record = Sample("S9002", Descriptor("mystery-goo", "direct", 1), 2.0)
        with self.assertRaises(IntakeRejected):
            desk.accept(sheet, record)
        self.assertEqual(desk.booked(), [])


class ReportTests(unittest.TestCase):
    def test_summary_has_one_line_per_matrix(self):
        sheet = bench_sheet(32)
        text = bench_summary(sheet)
        self.assertEqual(len(text.splitlines()), len(sheet.matrix_keys()))


if __name__ == "__main__":
    unittest.main()
