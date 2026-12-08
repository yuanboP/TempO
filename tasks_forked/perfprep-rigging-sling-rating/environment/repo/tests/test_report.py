import unittest

from riggingplan import plan, render, summary, yard_stock

from fixtures import sample_rig


class RenderTest(unittest.TestCase):
    def setUp(self):
        self.plan = plan(sample_rig(), yard_stock())

    def test_one_line_per_entry(self):
        self.assertEqual(len(render(self.plan).splitlines()), len(self.plan))

    def test_indentation_follows_depth(self):
        lines = render(self.plan).splitlines()
        self.assertFalse(lines[0].startswith(" "))
        self.assertTrue(lines[2].startswith("    "))

    def test_flags_are_appended(self):
        self.assertIn("[unbalanced]", render(self.plan).splitlines()[0])

    def test_summary_counts_points(self):
        self.assertEqual(summary(self.plan), "5 points, 1900.0 kg gross, 1 flagged")


if __name__ == "__main__":
    unittest.main()
