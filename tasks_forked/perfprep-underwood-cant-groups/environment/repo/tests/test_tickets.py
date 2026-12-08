import unittest

from underwood.coupes import Coupe
from underwood.roll import load_roll
from underwood.tickets import hang_tag, ticket_lines


class TicketTests(unittest.TestCase):
    def setUp(self):
        self.roll = load_roll()

    def test_hang_tag_format(self):
        coupe = Coupe("z9", "old-haw-17", 7, "2022/23")
        self.assertEqual(hang_tag(coupe, self.roll), "z9|hawthorn|7|2022/23")

    def test_ticket_lines_follow_input_order(self):
        coupes = [
            Coupe("p", "HAZ-M2-03", 2, "2024/25"),
            Coupe("q", "B1-WIT-12", 3, "2024/25"),
        ]
        self.assertEqual(
            ticket_lines(coupes, self.roll),
            ["p|hazel|2|2024/25", "q|withy|3|2024/25"],
        )


if __name__ == "__main__":
    unittest.main()
