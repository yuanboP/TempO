import unittest

from osiery.rods import Withy
from osiery.tickets import same_flex, softest_ticket, tickets_by_bed, tickets_in_year


def W(bed, year=2022, length=120, girth=12, colour="buff", stool="a"):
    return Withy(bed, year, length, girth, colour, stool)


class TicketTests(unittest.TestCase):
    def test_same_flex_on_one_bed(self):
        a, b = W("nalder", stool="1"), W("nalder", stool="2")
        self.assertTrue(same_flex(a, b))

    def test_same_flex_false_across_beds(self):
        self.assertFalse(same_flex(W("nalder"), W("wytham")))

    def test_tickets_by_bed(self):
        rods = [W("nalder", stool="1"), W("wytham"), W("nalder", stool="2")]
        groups = tickets_by_bed(rods)
        self.assertEqual(len(groups["nalder"]), 2)
        self.assertEqual(len(groups["wytham"]), 1)

    def test_softest_ticket(self):
        rods = [W("cricklade", length=200), W("wytham", length=80)]
        self.assertEqual(softest_ticket(rods).bed, "wytham")

    def test_tickets_in_year(self):
        rods = [W("nalder", 2021), W("nalder", 2022), W("wytham", 2022)]
        self.assertEqual(len(tickets_in_year(rods, 2022)), 2)
        self.assertEqual(len(tickets_in_year(rods, 2021)), 1)


if __name__ == "__main__":
    unittest.main()
