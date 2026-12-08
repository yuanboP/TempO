import unittest

from caskhall.desk import Desk
from caskhall.errors import ClosedDesk, UnboundExcise, UnknownCellar
from caskhall.marks import DEFAULT_EXCISE, HOUSE_CELLARS
from caskhall.slips import Dip


def slip(cask_no=7, cellar="west", aisle="A", gallons=120, wet=24):
    return {
        "cellar": cellar,
        "aisle": aisle,
        "cask_no": cask_no,
        "stated_gallons": gallons,
        "wet_inches": wet,
    }


class DeskTests(unittest.TestCase):
    def test_assigns_house_cellars(self):
        desk = Desk()
        self.assertEqual(tuple(desk.gauges), HOUSE_CELLARS)

    def test_dip_requires_excise(self):
        desk = Desk()
        with self.assertRaises(UnboundExcise):
            desk.dip(slip())

    def test_dip_returns_remaining_gallons(self):
        desk = Desk()
        desk.bind_excise(DEFAULT_EXCISE)
        got = desk.dip(slip(gallons=120, wet=24))
        self.assertIsInstance(got, Dip)
        self.assertEqual(got.remaining_gallons, 60.0)
        self.assertEqual(got.excise_mark, DEFAULT_EXCISE)
        self.assertEqual(got.cask_no, 7)
        self.assertEqual(got.cellar, "west")
        self.assertEqual(got.aisle, "A")

    def test_unknown_cellar(self):
        desk = Desk()
        desk.bind_excise(DEFAULT_EXCISE)
        with self.assertRaises(UnknownCellar):
            desk.dip(slip(cellar="north"))

    def test_prepare_then_dip_prepared(self):
        desk = Desk()
        desk.bind_excise(DEFAULT_EXCISE)
        prepared = desk.prepare_slip(slip(cask_no=3, wet=12))
        got = desk.dip_prepared(prepared)
        self.assertEqual(got.cask_no, 3)
        self.assertEqual(got.remaining_gallons, 30.0)

    def test_same_slip_twice_matches(self):
        desk = Desk()
        desk.bind_excise(DEFAULT_EXCISE)
        first = desk.dip(slip())
        second = desk.dip(slip())
        self.assertEqual(first, second)

    def test_close_then_dip_raises(self):
        desk = Desk()
        desk.bind_excise(DEFAULT_EXCISE)
        desk.close()
        with self.assertRaises(ClosedDesk):
            desk.dip(slip())

    def test_context_manager_closes(self):
        with Desk() as desk:
            desk.bind_excise(DEFAULT_EXCISE)
            desk.dip(slip())
        with self.assertRaises(ClosedDesk):
            desk.dip(slip())

    def test_custom_excise_mark(self):
        desk = Desk()
        desk.bind_excise("EX-99")
        got = desk.dip(slip())
        self.assertEqual(got.excise_mark, "EX-99")


if __name__ == "__main__":
    unittest.main()
