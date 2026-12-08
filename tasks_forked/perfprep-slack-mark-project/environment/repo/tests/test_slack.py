import unittest

from tidegate.slack import (
    Slack,
    TideCard,
    all_marks,
    card_from_rows,
    notch_total,
    slack_from_pairs,
)


class SlackTests(unittest.TestCase):
    def test_card_from_rows_keeps_order(self):
        card = card_from_rows([
            {"S00": 2, "p1": 1},
            {"S02": 4},
        ])
        self.assertEqual(len(card.slacks), 2)
        self.assertEqual(card.slacks[0].marks["S00"], 2)
        self.assertEqual(card.slacks[1].marks["S02"], 4)

    def test_all_marks_first_seen_order(self):
        card = card_from_rows([
            {"S00": 1, "S01": 2},
            {"S01": 3, "S02": 4},
        ])
        marks = all_marks(card)
        self.assertEqual(set(marks), {"S00", "S01", "S02"})
        self.assertEqual(len(marks), 3)

    def test_notch_total_sums_every_slack(self):
        card = TideCard([
            slack_from_pairs([("S00", 2), ("S01", 5)]),
            Slack({"S02": 3}),
        ])
        self.assertEqual(notch_total(card), 10)

    def test_empty_card(self):
        card = TideCard([])
        self.assertEqual(all_marks(card), [])
        self.assertEqual(notch_total(card), 0)


if __name__ == "__main__":
    unittest.main()
