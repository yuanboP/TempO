import unittest

from pressroom import build_job, plan_run


class PlanRunTest(unittest.TestCase):
    def setUp(self):
        self.job = build_job("catalogue", "roland-704", "gloss-90", 6)
        self.plan = plan_run(self.job)

    def test_header(self):
        self.assertEqual(self.plan["job"], "catalogue")
        self.assertEqual(self.plan["press"], "roland-704")
        self.assertEqual(self.plan["stock"], "gloss-90")

    def test_one_entry_per_form_in_order(self):
        self.assertEqual(len(self.plan["forms"]), 6)
        self.assertEqual([e["form"] for e in self.plan["forms"]], list(range(6)))

    def test_layout(self):
        entry = self.plan["forms"][0]
        self.assertEqual(entry["layout"], {"across": 4, "down": 2, "units": 4})

    def test_marks_are_per_unit(self):
        self.assertEqual(
            self.plan["forms"][2]["marks"], ["K:2", "C:2", "M:2", "Y:2"]
        )

    def test_offsets_cover_every_unit(self):
        offsets = self.plan["forms"][1]["offsets"]
        self.assertEqual(sorted(offsets), ["C", "K", "M", "Y"])
        for value in offsets.values():
            self.assertGreaterEqual(value, 0.0)

    def test_offsets_are_identical_across_forms(self):
        first = self.plan["forms"][0]["offsets"]
        for entry in self.plan["forms"][1:]:
            self.assertEqual(entry["offsets"], first)


if __name__ == "__main__":
    unittest.main()
