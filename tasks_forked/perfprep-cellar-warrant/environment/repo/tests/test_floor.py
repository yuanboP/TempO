import unittest

from caskhall.api import dip_cask, open_desk
from caskhall.desk import Desk
from caskhall.floor import rack_cask, rewet_cask, take_dip, vat_pair
from caskhall.marks import DEFAULT_EXCISE
from caskhall.slips import Dip, Racking, Vatting


def slip(cask_no=4, cellar="east", aisle="K", gallons=96, wet=36):
    return {
        "cellar": cellar,
        "aisle": aisle,
        "cask_no": cask_no,
        "stated_gallons": gallons,
        "wet_inches": wet,
    }


class FloorTests(unittest.TestCase):
    def setUp(self):
        self.desk = Desk()
        self.desk.bind_excise(DEFAULT_EXCISE)

    def test_take_dip_matches_desk(self):
        s = slip()
        self.assertEqual(take_dip(self.desk, s), self.desk.dip(s))

    def test_rack_cask(self):
        s = slip(cask_no=9)
        racking = rack_cask(self.desk, s, into_cask_no=40)
        self.assertIsInstance(racking, Racking)
        self.assertEqual(racking.into_cask_no, 40)
        self.assertEqual(racking.source.cask_no, 9)
        self.assertEqual(racking.gallons, 72.0)

    def test_vat_pair_sums_remaining(self):
        a = slip(cask_no=1, gallons=100, wet=24)
        b = slip(cask_no=2, gallons=80, wet=24)
        vatting = vat_pair(self.desk, a, b)
        self.assertIsInstance(vatting, Vatting)
        self.assertEqual(vatting.gallons, 90.0)
        self.assertEqual(vatting.left.cask_no, 1)
        self.assertEqual(vatting.right.cask_no, 2)

    def test_rewet_cask_returns_both_dips(self):
        s = slip(cask_no=5, gallons=120, wet=12)
        first, second = rewet_cask(self.desk, s, new_wet_inches=36)
        self.assertEqual(first.remaining_gallons, 30.0)
        self.assertEqual(second.remaining_gallons, 90.0)
        self.assertEqual(second.cask_no, 5)

    def test_dip_cask_matches_bound_desk(self):
        s = slip(cask_no=11, cellar="vault", aisle="M")
        via_api = dip_cask(s)
        via_desk = take_dip(self.desk, s)
        self.assertEqual(via_api, via_desk)
        self.assertIsInstance(via_api, Dip)
        self.assertEqual(via_api.excise_mark, DEFAULT_EXCISE)

    def test_open_desk_is_already_bound(self):
        desk = open_desk()
        try:
            got = desk.dip(slip(cellar="west"))
        finally:
            desk.close()
        self.assertEqual(got.excise_mark, DEFAULT_EXCISE)

    def test_floor_ops_share_a_desk(self):
        a = slip(cask_no=1, cellar="west", aisle="A")
        b = slip(cask_no=2, cellar="west", aisle="A")
        take_dip(self.desk, a)
        rack_cask(self.desk, b, into_cask_no=8)
        vat_pair(self.desk, a, b)
        rewet_cask(self.desk, a, new_wet_inches=40)


if __name__ == "__main__":
    unittest.main()
