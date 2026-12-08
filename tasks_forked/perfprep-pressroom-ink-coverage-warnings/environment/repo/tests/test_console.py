import unittest

from pressroom import build_job, describe_job, unit_limit


class ConsoleTest(unittest.TestCase):
    def setUp(self):
        self.job = build_job("insert", "heidel-xl8", "matte-115", 4)

    def test_describe_job(self):
        info = describe_job(self.job)
        self.assertEqual(info["job"], "insert")
        self.assertEqual(info["forms"], 4)
        self.assertEqual(info["units"], ["K", "C", "M", "Y", "S1", "S2"])
        self.assertEqual(sorted(info["limits"]), sorted(info["units"]))

    def test_unit_limit_matches_describe(self):
        info = describe_job(self.job)
        self.assertEqual(unit_limit(self.job, "S1"), info["limits"]["S1"])


class JobTest(unittest.TestCase):
    def test_pages_run_in_reading_order(self):
        job = build_job("insert", "roland-704", "uncoated-80", 3)
        self.assertEqual(job.forms[0].pages, [1, 2, 3, 4, 5, 6, 7, 8])
        self.assertEqual(job.forms[2].pages[0], 17)

    def test_separations_step_by_unit(self):
        job = build_job("insert", "roland-704", "uncoated-80", 1)
        self.assertEqual(job.separations, {"K": 150, "C": 175, "M": 200, "Y": 225})

    def test_densities_stay_in_range(self):
        job = build_job("insert", "heidel-xl8", "gloss-90", 5)
        for form in job.forms:
            for value in form.densities.values():
                self.assertTrue(0.0 <= value <= 0.99)


if __name__ == "__main__":
    unittest.main()
