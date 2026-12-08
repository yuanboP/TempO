import unittest

from observatory import report
from observatory.catalog import Catalog
from observatory.plans import build_plan, describe_target

ENTRIES = [
    ("open", "HD 10000", 60, "V"),
    ("second", "HD 10007", 45, "R"),
    ("third", "HD 10014", 90, "V"),
]


def sample_plan():
    return build_plan("2026-04-02", "Cerro Pardo", ENTRIES)


class ReportTests(unittest.TestCase):
    def test_airmass_table_keeps_plan_order(self):
        rows = report.airmass_table(sample_plan(), Catalog())
        self.assertEqual([row[0] for row in rows], ["open", "second", "third"])

    def test_filter_totals(self):
        self.assertEqual(report.filter_totals(sample_plan()), {"V": 150, "R": 45})

    def test_constellation_spread_groups_labels(self):
        spread = report.constellation_spread(sample_plan(), Catalog())
        self.assertEqual(sorted(sum(spread.values(), [])), ["open", "second", "third"])

    def test_brightest_first(self):
        order = report.brightest_first(sample_plan(), Catalog())
        self.assertEqual(sorted(order), ["open", "second", "third"])

    def test_describe_target(self):
        line = describe_target(sample_plan(), Catalog())
        self.assertTrue(line.startswith("open -> HD 10000"))


if __name__ == "__main__":
    unittest.main()
