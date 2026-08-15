"""Behaviour of journal posting."""

import unittest
from decimal import Decimal

from ledgerkit.journal import Journal, PostingError


class PostTest(unittest.TestCase):
    def _journal(self):
        journal = Journal()
        journal.post("2026-01-05", "assets:cash", "debit", "120.00", "AR")
        journal.post("2026-01-05", "revenue:sales", "credit", "120.00", "AR")
        return journal

    def test_post_appends_entries(self):
        journal = self._journal()
        self.assertEqual(len(journal.entries), 2)
        self.assertEqual(journal.entries[0].amount, Decimal("120.00"))
        self.assertEqual(journal.entries[1].side, "credit")

    def test_rejects_unknown_side(self):
        with self.assertRaises(PostingError):
            Journal().post("2026-01-05", "assets:cash", "withdraw", "5", "GJ")

    def test_rejects_negative_amount(self):
        with self.assertRaises(PostingError):
            Journal().post("2026-01-05", "assets:cash", "debit", "-5", "GJ")

    def test_rejects_unparseable_amount(self):
        with self.assertRaises(PostingError):
            Journal().post("2026-01-05", "assets:cash", "debit", "12x", "GJ")

    def test_rejects_bad_account_name(self):
        with self.assertRaises(PostingError):
            Journal().post("2026-01-05", "assets: cash", "debit", "5", "GJ")

    def test_rejects_empty_code(self):
        with self.assertRaises(PostingError):
            Journal().post("2026-01-05", "assets:cash", "debit", "5", "")

    def test_accounts_are_sorted_and_unique(self):
        journal = self._journal()
        journal.post("2026-01-06", "assets:cash", "debit", "1.00", "GJ")
        self.assertEqual(journal.accounts(), ["assets:cash", "revenue:sales"])


if __name__ == "__main__":
    unittest.main()
