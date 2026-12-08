import unittest

from foundry import alloys
from foundry.tickets import MouldTicket, normalise


class NormaliseTests(unittest.TestCase):
    def test_grade_becomes_canonical(self):
        ticket = normalise(MouldTicket("gx40", "M-1"))
        self.assertEqual(ticket.grade, "GX40")

    def test_blank_cavities_default(self):
        self.assertEqual(normalise(MouldTicket("LM25", "M-2")).cavities, 1)

    def test_given_cavities_kept(self):
        self.assertEqual(normalise(MouldTicket("LM25", "M-2", 6)).cavities, 6)

    def test_zero_cavities_rejected(self):
        with self.assertRaises(ValueError):
            normalise(MouldTicket("LM25", "M-2", 0))

    def test_unknown_grade_rejected(self):
        with self.assertRaises(alloys.UnknownGrade):
            normalise(MouldTicket("NOPE", "M-3"))


if __name__ == "__main__":
    unittest.main()
