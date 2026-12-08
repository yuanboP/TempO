import unittest

from pressroom import cli, context, imposition, jobs, reports, trapping


def sample_job():
    pages = [
        jobs.Page(1, "gloss-90", 0.2),
        jobs.Page(2, "gloss-90", 0.6),
        jobs.Page(3, "matte-120", 0.9),
        jobs.Page(4, "matte-120", 0.1),
    ]
    forms = [
        jobs.Form("A", "gloss-90", pages[:2]),
        jobs.Form("B", "matte-120", pages[2:]),
    ]
    return jobs.Job("J-100", "kba-105", pages, forms)


class PlanningTest(unittest.TestCase):
    def setUp(self):
        self.job = sample_job()
        self.ctx = context.RunContext("kba-105")

    def test_plan_forms(self):
        plans = imposition.plan_forms(self.ctx, self.job)
        self.assertEqual([p["form"] for p in plans], ["A", "B"])
        self.assertEqual([p["pages"] for p in plans], [2, 2])

    def test_trap_widths(self):
        widths = trapping.trap_widths(self.ctx, self.job)
        self.assertEqual(len(widths), 4)
        for w in widths:
            self.assertGreaterEqual(w, 0.08)

    def test_press_load_report(self):
        rows = reports.press_load_report(self.ctx, self.job)
        self.assertEqual([r["form"] for r in rows], ["A", "B"])

    def test_standalone_report(self):
        summary = reports.standalone_report(self.job)
        self.assertEqual(summary["job"], "J-100")
        self.assertEqual(summary["stocks"], ["gloss-90", "matte-120"])

    def test_cli(self):
        self.assertEqual(cli.main(["kba-105", "gloss-90", "0"]), "0.000000")
        self.assertEqual(cli.main(["kba-105"]).startswith("usage:"), True)

    def test_job_stocks(self):
        self.assertEqual(self.job.stocks(), ["gloss-90", "matte-120"])


if __name__ == "__main__":
    unittest.main()
