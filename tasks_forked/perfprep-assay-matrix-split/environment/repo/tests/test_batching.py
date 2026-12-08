import unittest

from assaylab import BatchPlan, SampleSheet, default_taxonomy

from tests.fixtures import bench_sheet


class BatchPlanTests(unittest.TestCase):
    def test_every_sample_is_planned_once(self):
        sheet = bench_sheet(50)
        plan = BatchPlan(sheet, capacity=4)
        planned = [sid for _key, ids in plan.batches for sid in ids]
        self.assertEqual(sorted(planned), sorted(sheet.sample_ids()))

    def test_batches_do_not_mix_matrices(self):
        sheet = bench_sheet(50)
        plan = BatchPlan(sheet, capacity=4)
        by_id = {r.sample_id: sheet.matrix_of(r) for r in sheet.records}
        for key, ids in plan.batches:
            self.assertTrue(all(by_id[sid] == key for sid in ids))

    def test_capacity_is_respected(self):
        plan = BatchPlan(bench_sheet(50), capacity=3)
        self.assertTrue(all(len(ids) <= 3 for _key, ids in plan.batches))

    def test_slots_number_from_one(self):
        plan = BatchPlan(bench_sheet(20), capacity=5)
        self.assertEqual(sorted(plan.runtime_slots()), list(range(1, plan.batch_count() + 1)))

    def test_bad_capacity(self):
        with self.assertRaises(ValueError):
            BatchPlan(bench_sheet(4), capacity=0)

    def test_empty_plan(self):
        plan = BatchPlan(SampleSheet(default_taxonomy(), []))
        self.assertEqual(plan.batches, ())


if __name__ == "__main__":
    unittest.main()
