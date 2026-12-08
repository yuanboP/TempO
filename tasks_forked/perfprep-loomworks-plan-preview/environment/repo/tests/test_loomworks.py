"""Tests for the loomworks package."""

import unittest

from loomworks import audit, drift, model, preview, reconcile, registry


def sample_frame():
    return model.Frame(
        name="F1",
        strands=[
            model.Strand("W-001", 1, 40, (model.Pick(0, "A"), model.Pick(1, "B"))),
            model.Strand("W-002", 2, 55, (model.Pick(0, "A"),)),
            model.Strand("W-003", 3, 12, ()),
        ],
    )


class NormalizeTest(unittest.TestCase):
    def test_case_and_space(self):
        self.assertEqual(registry.normalize_handle(" w-001 "), "W-001")
        self.assertEqual(registry.normalize_handle("w 001"), "W001")

    def test_prefix(self):
        self.assertEqual(registry.normalize_handle("warp/W-004"), "W-004")


class HandleMapTest(unittest.TestCase):
    def test_direct_handles(self):
        table = registry.build_handle_map(sample_frame())
        self.assertEqual(table["W-002"].tension, 55)

    def test_shaft_aliases(self):
        table = registry.build_handle_map(sample_frame())
        self.assertEqual(table["W-001/B"].position, 1)
        self.assertNotIn("W-003/A", table)

    def test_lowest_position_wins(self):
        frame = sample_frame()
        frame.strands.append(model.Strand("w-002", 9, 99, ()))
        table = registry.build_handle_map(frame)
        self.assertEqual(table["W-002"].position, 2)

    def test_strand_for(self):
        frame = sample_frame()
        self.assertIsNone(registry.strand_for(frame, "W-404"))
        self.assertEqual(registry.strand_for(frame, "warp/w-001").position, 1)


class ReconcileTest(unittest.TestCase):
    def test_mounts_new(self):
        frame = sample_frame()
        plan = model.Plan("p", [model.Spec("W-010", 30)])
        touched = reconcile.apply_plan(frame, plan)
        self.assertEqual(touched[0].position, 4)
        self.assertEqual(len(frame.strands), 4)

    def test_retensions(self):
        frame = sample_frame()
        reconcile.apply_plan(frame, model.Plan("p", [model.Spec("w-003", 77)]))
        self.assertEqual(registry.strand_for(frame, "W-003").tension, 77)

    def test_supersedes_renames(self):
        frame = sample_frame()
        plan = model.Plan("p", [model.Spec("W-020", 61, supersedes="W-002")])
        reconcile.apply_plan(frame, plan)
        self.assertEqual(len(frame.strands), 3)
        self.assertEqual(registry.strand_for(frame, "W-020").position, 2)
        self.assertIsNone(registry.strand_for(frame, "W-002"))


class DriftTest(unittest.TestCase):
    def test_rows_skip_unmounted(self):
        frame = sample_frame()
        plan = model.Plan("p", [model.Spec("W-001", 45), model.Spec("W-999", 10)])
        self.assertEqual(drift.drift_rows(frame, plan), [("W-001", 5)])

    def test_worst(self):
        frame = sample_frame()
        plan = model.Plan("p", [model.Spec("W-001", 45), model.Spec("W-003", 2)])
        self.assertEqual(drift.worst_drift(frame, plan), ("W-003", -10))


class AuditTest(unittest.TestCase):
    def test_unclaimed(self):
        frame = sample_frame()
        plan = model.Plan("p", [model.Spec("W-001", 40)])
        self.assertEqual(audit.unclaimed(frame, plan), ["W-002", "W-003"])

    def test_duplicates(self):
        frame = sample_frame()
        frame.strands.append(model.Strand("W-001", 8, 1, ()))
        self.assertEqual(audit.duplicate_handles(frame), ["W-001"])


class PreviewTest(unittest.TestCase):
    def test_describe_mounted(self):
        frame = sample_frame()
        text = preview.describe_spec(frame, model.Spec("warp/w-002", 55))
        self.assertEqual(text, "W-002: mounted at 2, tension 55")

    def test_describe_unmounted(self):
        frame = sample_frame()
        self.assertEqual(
            preview.describe_spec(frame, model.Spec("W-404", 1)), "W-404: unmounted"
        )


if __name__ == "__main__":
    unittest.main()
