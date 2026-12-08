import unittest

from malting.errors import SteepClosed
from malting.steep import HouseClerk, SteepBook, enter_steep, log_sack
from malting.barley import Steep
from tests.helpers import sack


class ClerkTests(unittest.TestCase):
    def test_enter_records_sacks_by_ticket(self):
        clerk = HouseClerk()
        a, b = sack("a"), sack("b")
        enter_steep(clerk, Steep(cistern="east", sacks=(a, b)))
        self.assertEqual(len(clerk.steeps), 1)
        self.assertIs(clerk.sack("a"), a)
        self.assertIs(clerk.sack("b"), b)
        self.assertIsNone(clerk.sack("missing"))


class SteepBookTests(unittest.TestCase):
    def test_close_writes_one_steep(self):
        clerk = HouseClerk()
        book = SteepBook(clerk, "east")
        book.add_sack(sack("a"))
        book.add_sack(sack("b"))
        book.add_sack(sack("c"))
        book.close()
        self.assertEqual(len(clerk.steeps), 1)
        self.assertEqual([s.ticket for s in clerk.steeps[0].sacks], ["a", "b", "c"])
        self.assertEqual(clerk.steeps[0].cistern, "east")

    def test_empty_close_writes_nothing(self):
        clerk = HouseClerk()
        SteepBook(clerk, "east").close()
        self.assertEqual(clerk.steeps, ())

    def test_second_close_is_idle(self):
        clerk = HouseClerk()
        book = SteepBook(clerk, "east")
        book.add_sack(sack("a"))
        book.close()
        book.close()
        self.assertEqual(len(clerk.steeps), 1)

    def test_add_after_close_raises(self):
        book = SteepBook(HouseClerk(), "east")
        book.close()
        with self.assertRaises(SteepClosed):
            book.add_sack(sack("a"))

    def test_context_commits_on_success(self):
        clerk = HouseClerk()
        with SteepBook(clerk, "west") as book:
            book.add_sack(sack("x"))
            book.add_sack(sack("y"))
        self.assertEqual(len(clerk.steeps), 1)
        self.assertEqual(len(clerk.steeps[0].sacks), 2)

    def test_context_drops_charge_on_error(self):
        clerk = HouseClerk()
        with self.assertRaises(RuntimeError):
            with SteepBook(clerk, "west") as book:
                book.add_sack(sack("x"))
                raise RuntimeError("cistern leak")
        self.assertEqual(clerk.steeps, ())
        self.assertIsNone(clerk.sack("x"))


class LogSackTests(unittest.TestCase):
    def test_returns_slip_and_holds_sack(self):
        clerk = HouseClerk()
        s = sack("lab-1")
        slip = log_sack(clerk, s, "east")
        self.assertEqual(slip.ticket, "lab-1")
        self.assertEqual(slip.cistern, "east")
        self.assertIs(clerk.sack("lab-1"), s)
        self.assertEqual(len(clerk.steeps), 1)
        self.assertEqual(clerk.steeps[0].sacks, (s,))

    def test_two_calls_are_two_steeps(self):
        clerk = HouseClerk()
        log_sack(clerk, sack("a"), "east")
        log_sack(clerk, sack("b"), "east")
        self.assertEqual(len(clerk.steeps), 2)


if __name__ == "__main__":
    unittest.main()
