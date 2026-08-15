"""Behaviour of the month-end close."""

import unittest
from decimal import Decimal

from ledgerkit.close import close_period
from ledgerkit.journal import Journal


def fixture():
    journal = Journal()
    journal.post("2026-01-05", "assets:cash", "debit", "120.00", "AR")
    journal.post("2026-01-05", "revenue:sales", "credit", "120.00", "AR")
    journal.post("2026-01-09", "expenses:office", "debit", "45.10", "AP")
    journal.post("2026-01-09", "assets:cash", "credit", "45.10", "AP")
    journal.post("2026-01-31", "assets:cash", "debit", "10.00", "GJ")
    journal.post("2026-02-02", "assets:cash", "debit", "500.00", "AR")
    journal.post("2026-02-02", "revenue:sales", "credit", "500.00", "AR")
    return journal


class CloseTest(unittest.TestCase):
    def test_movement_covers_only_the_period(self):
        report = close_period(fixture(), "2026-01")
        self.assertEqual(
            report["movement"]["assets:cash"],
            (Decimal("130.00"), Decimal("45.10")),
        )
        self.assertEqual(
            report["movement"]["revenue:sales"],
            (Decimal("0"), Decimal("120.00")),
        )

    def test_activity_groups_by_root(self):
        report = close_period(fixture(), "2026-01")
        self.assertEqual(report["activity"]["assets"], Decimal("84.90"))
        self.assertEqual(report["activity"]["revenue"], Decimal("-120.00"))
        self.assertEqual(report["activity"]["expenses"], Decimal("45.10"))

    def test_unbalanced_days_are_listed(self):
        report = close_period(fixture(), "2026-01")
        self.assertEqual(report["unbalanced"], ["2026-01-31"])

    def test_other_period_is_excluded(self):
        report = close_period(fixture(), "2026-02")
        self.assertEqual(
            report["movement"]["assets:cash"],
            (Decimal("500.00"), Decimal("0")),
        )
        self.assertEqual(report["unbalanced"], [])


if __name__ == "__main__":
    unittest.main()
