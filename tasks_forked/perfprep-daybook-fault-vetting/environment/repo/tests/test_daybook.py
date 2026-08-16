
import unittest

from daybook import Entry, Ledger, RejectedEntry
from daybook.report import accepted_ids, profiles_used, totals_by_account
from daybook.vetting import review_entry, stack_for


def entry(i, profile="cash", amount=100, account="a-main", memo="note"):
    return Entry(f"e{i}", profile, amount, account, memo)


class TestVetting(unittest.TestCase):
    def test_review_accepts(self):
        self.assertTrue(review_entry(entry(1)))

    def test_review_rejects(self):
        with self.assertRaises(RejectedEntry):
            review_entry(entry(2, amount=-5))

    def test_stack_is_reused(self):
        self.assertIs(stack_for("cash"), stack_for("cash"))

    def test_profile_rules_differ(self):
        with self.assertRaises(RejectedEntry):
            review_entry(entry(3, profile="payroll", account="a-main"))


class TestLedger(unittest.TestCase):
    def test_post_entry(self):
        led = Ledger()
        self.assertEqual(led.post_entry(entry(4)), "e4")
        self.assertEqual(led.count(), 1)

    def test_post_run(self):
        led = Ledger()
        self.assertEqual(len(led.post_run([entry(5), entry(6)])), 2)

    def test_post_run_empty(self):
        self.assertEqual(Ledger().post_run([]), [])

    def test_balance(self):
        led = Ledger()
        led.post_entry(entry(7, amount=40))
        led.post_entry(entry(8, amount=60))
        self.assertEqual(led.balance("a-main"), 100)


class TestReport(unittest.TestCase):
    def test_accepted_ids(self):
        self.assertEqual(accepted_ids([entry(9), entry(10, amount=-1)]), ["e9"])

    def test_totals(self):
        self.assertEqual(totals_by_account([entry(11, amount=5)]), {"a-main": 5})

    def test_profiles_used(self):
        self.assertEqual(profiles_used([entry(12), entry(13, profile="petty")]),
                         ["cash", "petty"])


if __name__ == "__main__":
    unittest.main()
