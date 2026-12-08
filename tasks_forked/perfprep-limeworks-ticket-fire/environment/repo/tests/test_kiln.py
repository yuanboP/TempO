import unittest

from limeworks.book import house_book
from limeworks.clerk import morning_draw, night_watch, weigh_burden
from limeworks.dress import dress_charge
from limeworks.errors import MismatchedStone, UnknownBurn
from limeworks.kiln import Kiln
from limeworks.stock import YardStock
from limeworks.stone import StoneLoad


def make_kiln() -> Kiln:
    return Kiln(house_book(), YardStock())


class KilnTests(unittest.TestCase):
    def test_load_returns_the_same_dressing(self) -> None:
        kiln = make_kiln()
        first = kiln.load("chalk-four")
        second = kiln.load("chalk-four")
        self.assertIs(first, second)

    def test_named_paths_share_the_filed_dressing(self) -> None:
        kiln = make_kiln()
        kiln.fire("lime-hydrate", StoneLoad("limestone", 12.0))
        kiln.bank("lime-hydrate")
        kiln.poke_plan("lime-hydrate")
        self.assertIs(kiln.load("lime-hydrate"), kiln.load("lime-hydrate"))

    def test_fire_matches_direct_issue(self) -> None:
        kiln = make_kiln()
        load = StoneLoad("chalk", 10.0, moisture_pct=5.0)
        sheet = kiln.fire("chalk-four", load)
        self.assertEqual(sheet.stone_kind, "chalk")
        self.assertEqual(sheet.charged_tonnes, 10.0)
        self.assertEqual(len(sheet.layers), 4)
        self.assertAlmostEqual(sum(layer.tonnes for layer in sheet.layers), 10.0, places=3)
        self.assertGreater(sheet.yield_tonnes, 0)
        self.assertEqual(sheet.finish_steps, ("draw", "cool", "break"))

    def test_hydrate_yield_is_lower_than_quick(self) -> None:
        kiln = make_kiln()
        hydrate = kiln.fire("lime-hydrate", StoneLoad("limestone", 9.0))
        kiln.book.put(
            "lime-quick",
            "stone: limestone\nlayers: 3\neye: 1\ndamper: open\npoke: 2\nfinish: quick\n",
        )
        quick = kiln.fire("lime-quick", StoneLoad("limestone", 9.0))
        self.assertLess(hydrate.yield_tonnes, quick.yield_tonnes)
        self.assertEqual(hydrate.finish_steps[1], "slake")

    def test_bank_and_poke_plan(self) -> None:
        kiln = make_kiln()
        notes = kiln.bank("marble-bank")
        self.assertTrue(any(n.startswith("damper") for n in notes))
        self.assertTrue(any("rest" in n for n in notes))
        plan = kiln.poke_plan("marble-bank")
        self.assertEqual(plan, list(kiln.load("marble-bank").poke_order))

    def test_burden_scales_to_the_load(self) -> None:
        kiln = make_kiln()
        masses = kiln.burden_for("chalk-four", StoneLoad("chalk", 8.0))
        self.assertEqual(len(masses), 4)
        self.assertAlmostEqual(sum(masses), 8.0, places=3)

    def test_from_ticket_matches_dress_charge(self) -> None:
        kiln = make_kiln()
        source = "stone: dolomite\nlayers: 2\neye: 1\ndamper: half\npoke: 2\nfinish: quick\n"
        self.assertEqual(kiln.from_ticket(source), dress_charge(source, kiln.yard))
        self.assertFalse(kiln.book.has("dolomite"))

    def test_preview_uses_from_ticket(self) -> None:
        kiln = make_kiln()
        source = kiln.book.source_for("chalk-four")
        self.assertEqual(kiln.preview(source), kiln.from_ticket(source))

    def test_unknown_burn(self) -> None:
        kiln = make_kiln()
        with self.assertRaises(UnknownBurn):
            kiln.fire("ghost", StoneLoad("chalk", 1.0))

    def test_mismatched_stone(self) -> None:
        kiln = make_kiln()
        with self.assertRaises(MismatchedStone):
            kiln.fire("chalk-four", StoneLoad("marble", 4.0))

    def test_clerk_routes_through_named_burns(self) -> None:
        kiln = make_kiln()
        load = StoneLoad("chalk", 6.0)
        sheet, banking = morning_draw(kiln, "chalk-four", load)
        self.assertEqual(sheet.stone_kind, "chalk")
        self.assertTrue(banking)
        self.assertEqual(night_watch(kiln, "chalk-four"), kiln.poke_plan("chalk-four"))
        self.assertAlmostEqual(weigh_burden(kiln, "chalk-four", load), 6.0, places=3)

    def test_book_listing(self) -> None:
        kiln = make_kiln()
        self.assertEqual(kiln.book.names(), ["chalk-four", "lime-hydrate", "marble-bank"])
        self.assertIn("chalk-four", kiln.book)


if __name__ == "__main__":
    unittest.main()
