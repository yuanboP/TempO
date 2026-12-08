import unittest

from assaylab import adhoc

from tests.fixtures import PANELS, SOIL, WATER


class AdhocTests(unittest.TestCase):
    def test_assess_sample(self):
        verdict = adhoc.assess_sample(WATER, PANELS[1])
        self.assertEqual(verdict.grade, "reject")
        self.assertEqual(verdict.sample_id, "S-2")

    def test_channels_used(self):
        self.assertEqual(adhoc.channels_used(SOIL), ["lead", "moisture"])

    def test_flags_declared(self):
        self.assertEqual(adhoc.flags_declared(WATER), ["alkaline", "cloudy"])

    def test_outline(self):
        outline = adhoc.outline(WATER)
        self.assertEqual(outline["channels"], ["ph", "turbidity"])
        self.assertEqual(outline["grades"], ["pass", "reject", "rework"])

    def test_check_reports_problems(self):
        self.assertEqual(adhoc.check(WATER), [])
        self.assertEqual(len(adhoc.check("wobble ph")), 1)


class ReportTests(unittest.TestCase):
    def test_sheet(self):
        from assaylab import report

        verdicts = [adhoc.assess_sample(WATER, sample) for sample in PANELS]
        self.assertEqual(report.grade_counts(verdicts), {"pass": 1, "reject": 1, "rework": 1})
        self.assertEqual(report.flag_counts(verdicts)["cloudy"], 2)
        self.assertEqual(report.bench_sheet(verdicts)[0], "S-1 pass -")
        self.assertAlmostEqual(report.channel_mean(verdicts, "ph"), 7.766666, places=4)


if __name__ == "__main__":
    unittest.main()
