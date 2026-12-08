import unittest

from assaykit.report import format_reading, format_run, summarise
from assaykit.runs import run_batch
from assaykit.samples import Sample

TRAY = [Sample("T1", 0.42), Sample("T2", 0.00)]


class ReportTests(unittest.TestCase):
    def test_reading_line_carries_id_and_flag(self):
        reading = run_batch(TRAY, "serum-basic")[0]
        line = format_reading(reading)
        self.assertIn("T1", line)
        self.assertIn("ok", line)

    def test_summarise_counts_every_flag(self):
        counts = summarise(run_batch(TRAY, "serum-basic"))
        self.assertEqual(counts["ok"], 1)
        self.assertEqual(counts["low"], 1)
        self.assertEqual(counts["saturated"], 0)

    def test_run_text_has_header_and_totals(self):
        text = format_run("serum-basic", run_batch(TRAY, "serum-basic"))
        self.assertTrue(text.startswith("profile: serum-basic"))
        self.assertIn("totals:", text.splitlines()[-1])


if __name__ == "__main__":
    unittest.main()
