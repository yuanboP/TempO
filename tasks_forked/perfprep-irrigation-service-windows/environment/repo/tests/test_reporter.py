import unittest

from greenhouse import planner, reporter
from greenhouse.cycle import CycleView
from tests.common import bench


class ReporterTest(unittest.TestCase):
    def test_manifold_digest(self):
        zones, registry = bench(8)
        view = CycleView(registry)
        self.assertEqual(
            reporter.manifold_digest(zones, view)[0], "A: bed-00,bed-04"
        )

    def test_service_board_shape(self):
        zones, registry = bench(4)
        view = CycleView(registry)
        board = reporter.service_board(zones, view)
        self.assertEqual(len(board), 4)
        for line in board:
            self.assertRegex(line, r"^bed-\d\d \d+-\d+$")

    def test_schedule_has_windows(self):
        zones, registry = bench(4)
        view = CycleView(registry)
        schedule = planner.build_schedule(zones, view)
        self.assertEqual(schedule[0]["zone"], "bed-00")
        self.assertEqual(len(schedule[0]["window"]), 2)

    def test_due_before(self):
        zones, registry = bench(4)
        view = CycleView(registry)
        self.assertEqual(view.due_before(0), [])
        self.assertEqual(len(view.due_before(10 ** 6)), 4)


if __name__ == "__main__":
    unittest.main()
