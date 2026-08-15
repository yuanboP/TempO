"""Behaviour of the per-account totals helpers."""

import unittest
from decimal import Decimal

from ledgerkit.journal import Journal
from ledgerkit.totals import (
    code_total,
    codes_used,
    credit_total,
    debit_total,
    entry_count,
    net_change,
)


def fixture():
    journal = Journal()
    journal.post("2026-01-05", "assets:cash", "debit", "120.00", "AR")
    journal.post("2026-01-05", "revenue:sales", "credit", "120.00", "AR")
    journal.post("2026-01-09", "assets:cash", "credit", "45.10", "AP")
    journal.post("2026-01-09", "expenses:office", "debit", "45.10", "AP")
    journal.post("2026-01-15", "assets:cash", "debit", "9.99", "AR")
    return journal


class TotalsTest(unittest.TestCase):
    def test_debit_total(self):
        self.assertEqual(debit_total(fixture(), "assets:cash"), Decimal("129.99"))

    def test_credit_total(self):
        self.assertEqual(credit_total(fixture(), "assets:cash"), Decimal("45.10"))

    def test_net_change(self):
        self.assertEqual(net_change(fixture(), "assets:cash"), Decimal("84.89"))

    def test_entry_count(self):
        self.assertEqual(entry_count(fixture(), "assets:cash"), 3)

    def test_codes_used_are_sorted(self):
        self.assertEqual(codes_used(fixture(), "assets:cash"), ["AP", "AR"])

    def test_code_total(self):
        self.assertEqual(code_total(fixture(), "assets:cash", "AR"), Decimal("129.99"))
        self.assertEqual(code_total(fixture(), "assets:cash", "AP"), Decimal("-45.10"))

    def test_unused_account_is_zero(self):
        self.assertEqual(debit_total(fixture(), "equity:opening"), Decimal("0"))
        self.assertEqual(entry_count(fixture(), "equity:opening"), 0)
        self.assertEqual(codes_used(fixture(), "equity:opening"), [])


if __name__ == "__main__":
    unittest.main()
