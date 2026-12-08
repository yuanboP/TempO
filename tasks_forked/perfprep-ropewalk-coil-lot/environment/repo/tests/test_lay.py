import unittest

from ropewalk.coils import Coil
from ropewalk.garnish import Garnish
from ropewalk.lay import compile_lay, strike
from ropewalk.specs import LaySpec
from ropewalk.yarns import catalogue


class CompileLayTests(unittest.TestCase):
    def setUp(self):
        self.spec = LaySpec(
            catalogue("sisal"),
            strands=4,
            twist_dir="Z",
            twist_per_metre=32.0,
            garnish=(Garnish("worming", 0.25), Garnish("whipping", 0.9)),
        )

    def test_plan_fields(self):
        plan = compile_lay(self.spec)
        self.assertEqual(plan.strand_count, 4)
        self.assertEqual(plan.twist_dir, "Z")
        self.assertAlmostEqual(plan.helix_pitch, 1000.0 / 32.0)
        self.assertEqual(len(plan.tension_knots), 32)
        self.assertEqual(set(plan.garnish_map), {"worming", "whipping"})
        self.assertEqual(len(plan.lay_mark), 10)

    def test_matching_specs_share_mark(self):
        other = LaySpec(
            catalogue("sisal"),
            strands=4,
            twist_dir="Z",
            twist_per_metre=32.0,
            garnish=(Garnish("worming", 0.25), Garnish("whipping", 0.9)),
        )
        self.assertEqual(compile_lay(self.spec).lay_mark, compile_lay(other).lay_mark)

    def test_strike_turns_follow_length(self):
        plan = compile_lay(self.spec)
        short = strike(plan, Coil(tag="S", length_m=10.0))
        long = strike(plan, Coil(tag="L", length_m=20.0))
        self.assertEqual(short.lay_mark, long.lay_mark)
        self.assertGreater(long.turns, short.turns)
        self.assertAlmostEqual(long.turns / short.turns, 2.0, places=5)


if __name__ == "__main__":
    unittest.main()
