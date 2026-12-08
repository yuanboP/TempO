import unittest

from orchard import audit, hydraulics

from .fixtures import small_block


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.root = small_block()

    def test_total_matches_the_survey(self):
        report = audit.block_report(self.root, 50.0)
        self.assertAlmostEqual(
            report["total_draw"], hydraulics.survey(self.root)["root"]
        )

    def test_node_count(self):
        report = audit.block_report(self.root, 50.0)
        self.assertEqual(report["nodes"], len(list(self.root.walk())))

    def test_pulses_cover_the_total(self):
        report = audit.block_report(self.root, 12.0)
        self.assertGreaterEqual(report["pulses"] * 12.0, report["total_draw"])

    def test_worst_offenders_are_ranked(self):
        ranked = audit.worst_offenders(self.root, 3)
        values = [value for _, value in ranked]
        self.assertEqual(values, sorted(values, reverse=True))


if __name__ == "__main__":
    unittest.main()
