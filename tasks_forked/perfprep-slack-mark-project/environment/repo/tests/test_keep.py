import unittest

from tidegate.keep import (
    close_all,
    inspect_opening,
    lower_paddle,
    raise_paddle,
    set_opening,
    walk_roster,
)
from tidegate.plan import culvert_for_paddle, roster
from tidegate.stock import west_marsh


class KeepTests(unittest.TestCase):
    def test_raise_and_lower_track_opening_and_flow(self):
        yard = west_marsh()
        paddle = roster(yard)[1]
        culvert = culvert_for_paddle(yard, paddle)
        self.assertEqual(raise_paddle(yard, paddle, 3), 3)
        self.assertEqual(paddle.opening, 3)
        self.assertEqual(culvert.flow, 3 * paddle.span)
        self.assertEqual(lower_paddle(yard, paddle, 1), 2)
        self.assertEqual(culvert.flow, 2 * paddle.span)

    def test_set_opening_replaces_the_notch(self):
        yard = west_marsh()
        paddle = roster(yard)[0]
        set_opening(yard, paddle, 4)
        set_opening(yard, paddle, 1)
        self.assertEqual(paddle.opening, 1)

    def test_lower_past_sill_is_rejected(self):
        yard = west_marsh()
        paddle = roster(yard)[0]
        with self.assertRaises(ValueError):
            lower_paddle(yard, paddle, 1)

    def test_inspect_uses_the_bound_culvert(self):
        yard = west_marsh()
        paddle = roster(yard)[2]
        info = inspect_opening(yard, paddle)
        self.assertEqual(info["paddle"], paddle.key)
        self.assertEqual(info["scribe"], paddle.scribe)
        self.assertEqual(info["culvert"], paddle.culvert.name)

    def test_walk_roster_covers_the_yard(self):
        yard = west_marsh()
        walked = walk_roster(yard)
        self.assertEqual(len(walked), 6)
        self.assertEqual([row["paddle"] for row in walked], [
            p.key for p in roster(yard)
        ])

    def test_close_all_zeros_every_opening(self):
        yard = west_marsh()
        for paddle in roster(yard):
            raise_paddle(yard, paddle, 2)
        close_all(yard)
        for paddle in roster(yard):
            self.assertEqual(paddle.opening, 0)


if __name__ == "__main__":
    unittest.main()
