import unittest

from loomworks.drafts import Draft, compile_shed_plan, float_grade


def tiny():
    return Draft(
        draft_id="t",
        name="tiny",
        shafts=2,
        threading=(0, 1, 0, 1, 1, 1),
        tieup=(frozenset({0}), frozenset({1}), frozenset({0, 1})),
        treadling=(0, 1, 2),
    )


class TestDrafts(unittest.TestCase):
    def test_shed_rows(self):
        plan = compile_shed_plan(tiny())
        self.assertEqual(plan.shed(0), (True, False, True, False, False, False))
        self.assertEqual(plan.shed(1), (False, True, False, True, True, True))
        self.assertEqual(plan.shed(2), (True,) * 6)

    def test_lift_counts_and_floats(self):
        plan = compile_shed_plan(tiny())
        self.assertEqual(plan.lift_counts, (2, 4, 6))
        self.assertEqual(plan.floats, (1, 3, 6))

    def test_method_matches_function(self):
        draft = tiny()
        self.assertEqual(draft.shed_plan(), compile_shed_plan(draft))
        self.assertEqual(draft.end_count(), 6)

    def test_float_grade(self):
        self.assertEqual(float_grade(1), "firm")
        self.assertEqual(float_grade(7), "supple")
        self.assertEqual(float_grade(12), "slack")
        self.assertEqual(float_grade(40), "unstable")


if __name__ == "__main__":
    unittest.main()
