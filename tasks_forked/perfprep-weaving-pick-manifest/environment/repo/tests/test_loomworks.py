import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loomworks import compile as compile_mod
from loomworks import loom, probe, render, report
from loomworks.draft import Draft, DraftError, sateen_draft, twill_draft


class DraftTests(unittest.TestCase):
    def test_shape(self):
        d = twill_draft("plain", shafts=4, ends=16, picks=8)
        self.assertEqual(d.end_count, 16)
        self.assertEqual(d.pick_count, 8)
        self.assertEqual(d.shaft_count, 4)
        self.assertEqual(d.treadle_count, 4)

    def test_colors_wrap(self):
        d = twill_draft("plain", shafts=4, ends=8, picks=8)
        self.assertEqual(d.weft_color(0), d.weft_color(3))
        self.assertEqual(d.warp_color(0), d.warp_color(2))


class CompileTests(unittest.TestCase):
    def test_shed_width(self):
        d = twill_draft("t", shafts=4, ends=12, picks=6)
        plan = compile_mod.build_plan(d)
        self.assertEqual(plan.pick_count, 6)
        for pick in range(6):
            self.assertEqual(len(plan.shed_at(pick)), 12)

    def test_twill_lifts_two_shafts(self):
        d = twill_draft("t", shafts=4, ends=12, picks=4)
        plan = compile_mod.build_plan(d)
        self.assertEqual(plan.lift_at(0), (0, 1))
        self.assertEqual(plan.lift_at(3), (0, 3))

    def test_sateen_lifts_one_shaft(self):
        d = sateen_draft("s", shafts=5, ends=10, picks=5)
        plan = compile_mod.build_plan(d)
        for pick in range(5):
            self.assertEqual(len(plan.lift_at(pick)), 1)

    def test_bad_treadle(self):
        d = Draft("bad", (0, 1), (7,), ((0,), (1,)))
        with self.assertRaises(DraftError):
            compile_mod.build_plan(d)

    def test_empty_tieup_entry(self):
        d = Draft("bad", (0, 1), (0,), ((),))
        with self.assertRaises(DraftError):
            compile_mod.build_plan(d)


class ProbeTests(unittest.TestCase):
    def test_rows_match_plan(self):
        d = twill_draft("t", shafts=4, ends=12, picks=4)
        plan = compile_mod.build_plan(d)
        for pick in range(4):
            self.assertEqual(probe.lift_row(d, pick), plan.lift_at(pick))
            self.assertEqual(probe.shed_row(d, pick), plan.shed_at(pick))
            self.assertEqual(probe.float_row(d, pick), plan.float_at(pick))
            self.assertEqual(probe.selvage_row(d, pick), plan.selvage_at(pick))


class RenderTests(unittest.TestCase):
    def test_grid_shape(self):
        d = twill_draft("t", shafts=4, ends=8, picks=5)
        rows = render.render_grid(d)
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(len(row) == 8 for row in rows))

    def test_selvages_are_sides(self):
        d = twill_draft("t", shafts=4, ends=8, picks=5)
        self.assertTrue(set(render.render_selvages(d)) <= {"left", "right"})


class LoomTests(unittest.TestCase):
    def test_weave_runs_to_the_end(self):
        d = twill_draft("t", shafts=4, ends=8, picks=6)
        run = loom.LoomRun(d)
        shots = run.weave()
        self.assertEqual(len(shots), 6)
        self.assertTrue(run.finished)
        self.assertEqual(shots[0]["shafts"], (0, 1))

    def test_treadle_order(self):
        d = twill_draft("t", shafts=4, ends=8, picks=4)
        pairs = loom.treadle_order(d)
        self.assertEqual([t for t, _ in pairs], [0, 1, 2, 3])


class ReportTests(unittest.TestCase):
    def test_summary_fields(self):
        d = twill_draft("t", shafts=4, ends=16, picks=8)
        got = report.summarize(d)
        self.assertEqual(got["picks"], 8)
        self.assertEqual(got["ends"], 16)
        self.assertEqual(got["max_float"], max(report.float_profile(d)))

    def test_balance_is_a_fraction(self):
        d = twill_draft("t", shafts=4, ends=16, picks=8)
        value = report.balance(d)
        self.assertGreater(value, 0.0)
        self.assertLess(value, 1.0)

    def test_weft_tally_totals(self):
        d = twill_draft("t", shafts=4, ends=8, picks=9)
        self.assertEqual(sum(report.weft_tally(d).values()), 9)


if __name__ == "__main__":
    unittest.main()
