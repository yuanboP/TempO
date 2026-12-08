import unittest

from tidegate.paddles import list_paddles, paddle_matching
from tidegate.plan import commissioned_plan, culvert_for_paddle, roster
from tidegate.stock import east_spit, west_marsh


class PlanTests(unittest.TestCase):
    def test_plan_covers_every_laid_paddle(self):
        yard = west_marsh()
        plan = commissioned_plan(yard)
        laid = list_paddles(yard)
        self.assertEqual(set(plan), set(laid))
        for paddle in laid:
            self.assertIs(plan[paddle], paddle.culvert)

    def test_plan_is_the_same_object_on_a_second_look(self):
        yard = west_marsh()
        first = commissioned_plan(yard)
        second = commissioned_plan(yard)
        self.assertIs(first, second)

    def test_culvert_for_paddle_matches_the_plan(self):
        yard = east_spit()
        for paddle in roster(yard):
            self.assertIs(culvert_for_paddle(yard, paddle), paddle.culvert)

    def test_roster_follows_laid_order(self):
        yard = west_marsh()
        self.assertEqual(roster(yard), tuple(list_paddles(yard)))

    def test_paddle_matching_by_scribe_and_key(self):
        yard = west_marsh()
        by_scribe = paddle_matching(yard, "S03")
        by_key = paddle_matching(yard, "p3")
        self.assertIs(by_scribe, by_key)
        self.assertEqual(by_scribe.scribe, "S03")

    def test_paddle_matching_unknown_mark(self):
        yard = west_marsh()
        with self.assertRaises(KeyError):
            paddle_matching(yard, "no-such-mark")

    def test_culvert_for_paddle_rejects_a_stranger(self):
        a = west_marsh()
        b = east_spit()
        stranger = roster(b)[0]
        with self.assertRaises(KeyError):
            culvert_for_paddle(a, stranger)


if __name__ == "__main__":
    unittest.main()
