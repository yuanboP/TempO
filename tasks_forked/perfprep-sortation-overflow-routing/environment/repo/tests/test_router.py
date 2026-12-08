import unittest

from sortation import shifts
from sortation.lanes import Lane
from sortation.parcels import Parcel, parse_manifest
from sortation.plan import Plan
from sortation.router import Router


def parcel(code):
    return Parcel(code, 500, 3)


class RouterTest(unittest.TestCase):
    def setUp(self):
        self.plan = Plan.from_config(shifts.MORNING)
        self.router = Router(self.plan)

    def test_first_matching_lane_wins(self):
        self.assertEqual(self.router.dispatch(parcel("NE/12/TRAY")), "L2")
        self.assertEqual(self.router.dispatch(parcel("EX/12/TRAY/X")), "L5")

    def test_closed_lane_is_never_used_directly(self):
        plan = Plan([Lane("A", "RT/##/*", 5, False), Lane("B", "NW/##/*", 5)])
        router = Router(plan)
        self.assertIsNone(router.dispatch(parcel("RT/12/TRAY")))
        self.assertEqual(router.tally(), {"A": 0, "B": 0})

    def test_capacity_moves_traffic_along(self):
        plan = Plan([Lane("A", "NW/##/*", 1), Lane("B", "NW/**", 5)])
        router = Router(plan)
        self.assertEqual(router.dispatch(parcel("NW/01/TRAY")), "A")
        self.assertEqual(router.dispatch(parcel("NW/02/TRAY")), "B")
        self.assertEqual(router.tally(), {"A": 1, "B": 1})

    def test_run_over_manifest(self):
        parcels = parse_manifest([
            "NE/12/TRAY,500,3",
            "# comment",
            "EX/12/TRAY/X,900,1",
        ])
        self.assertEqual(self.router.run(parcels), ["L2", "L5"])

    def test_plain_codes_are_accepted(self):
        self.assertEqual(self.router.dispatch("NE/12/TRAY"), "L2")


if __name__ == "__main__":
    unittest.main()
