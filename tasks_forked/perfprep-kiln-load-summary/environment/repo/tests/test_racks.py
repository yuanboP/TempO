import unittest

from kilnhouse import racks, schedule
from kilnhouse.pieces import Piece, total_shelf_cm
from kilnhouse.studio import Studio
from tests.support import drop_studio_folder, make_studio_folder

PIECES = [
    Piece("bowl-1", "ash-01", 22),
    Piece("bowl-2", "celadon-04", 18),
    Piece("plate-1", "shino-02", 30),
    Piece("mug-1", "tenmoku-07", 12),
    Piece("mug-2", "matte-white", 12),
    Piece("vase-1", "not-a-glaze", 25),
]


class RackTest(unittest.TestCase):
    def setUp(self):
        self.root = make_studio_folder()
        self.addCleanup(drop_studio_folder, self.root)
        self.studio = Studio(self.root)

    def test_plan_groups_by_cone(self):
        self.assertEqual(
            racks.plan_rack(self.studio, PIECES),
            {10: ["bowl-1", "bowl-2", "plate-1"], 6: ["mug-1", "mug-2"]},
        )

    def test_conflicts(self):
        self.assertEqual(racks.rack_conflicts(self.studio, PIECES), ["plate-1"])

    def test_shelf_count(self):
        self.assertEqual(racks.shelf_count(PIECES), 3)
        self.assertEqual(total_shelf_cm(PIECES), 119)

    def test_schedule(self):
        self.assertEqual(
            schedule.firing_schedule(self.studio, PIECES),
            [
                {"cone": 6, "ramp_c_per_hour": 130, "hold_minutes": 25},
                {"cone": 10, "ramp_c_per_hour": 80, "hold_minutes": 30},
            ],
        )

    def test_total_minutes(self):
        self.assertEqual(schedule.total_minutes(self.studio, PIECES), 79)


if __name__ == "__main__":
    unittest.main()
