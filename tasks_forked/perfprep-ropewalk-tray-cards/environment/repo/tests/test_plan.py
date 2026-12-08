import unittest

from ropewalk.errors import DuplicateMark
from ropewalk.plan import LayPlan
from ropewalk.spindle import Spindle
from ropewalk.strand import Strand

from tests.fixtures import sample_plan


class TestStrandAndSpindle(unittest.TestCase):
    def test_strand_rejects_empty_key(self):
        with self.assertRaises(ValueError):
            Strand("", "S", 3)

    def test_strand_rejects_bad_twist(self):
        with self.assertRaises(ValueError):
            Strand("x", "left", 3)

    def test_spindle_rejects_empty_mark(self):
        strand = Strand("x", "S", 3)
        with self.assertRaises(ValueError):
            Spindle("", strand, 1)

    def test_spindle_rejects_bad_hook(self):
        strand = Strand("x", "S", 3)
        with self.assertRaises(ValueError):
            Spindle("A", strand, 1, hook="bent")


class TestLayPlan(unittest.TestCase):
    def test_marks_follow_walk_order(self):
        plan = sample_plan()
        self.assertEqual(plan.marks, ("H-1", "H-1b", "S-3", "S-4", "V-9"))
        self.assertEqual(len(plan), 5)

    def test_register_groups_shared_strand_keys(self):
        plan = sample_plan()
        grouped = plan._register.by_key
        self.assertEqual(len(grouped["heart-yarn"]), 2)
        self.assertEqual(len(grouped["shroud"]), 2)
        self.assertEqual(len(grouped["serving"]), 1)

    def test_register_maps_each_mark(self):
        plan = sample_plan()
        self.assertEqual(plan._register.by_mark["S-3"].strand.key, "shroud")
        self.assertEqual(plan._register.by_mark["V-9"].whorl, 2)

    def test_duplicate_mark_is_rejected(self):
        strand = Strand("x", "S", 2)
        with self.assertRaises(DuplicateMark):
            LayPlan([Spindle("A", strand, 1), Spindle("A", strand, 2)])

    def test_spindle_list_length_and_repr(self):
        plan = sample_plan()
        self.assertEqual(len(plan.spindles), 5)
        self.assertEqual(repr(plan.spindles), "SpindleList(5)")


if __name__ == "__main__":
    unittest.main()
