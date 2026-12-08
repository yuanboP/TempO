import unittest

from limeworks.book import house_book
from limeworks.dress import dress_charge
from limeworks.errors import EmptyTicket, UnknownStone
from limeworks.stock import YardStock


class DressChargeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.yard = YardStock()
        self.book = house_book()

    def test_layer_count_matches_ticket(self) -> None:
        dressing = dress_charge(self.book.source_for("chalk-four"), self.yard)
        self.assertEqual(len(dressing.layers), 4)
        self.assertEqual(dressing.stone_kind, "chalk")
        self.assertEqual(dressing.eyes, 2)
        self.assertEqual(dressing.finish, "quick")

    def test_hydrate_finish_uses_slake_steps(self) -> None:
        dressing = dress_charge(self.book.source_for("lime-hydrate"), self.yard)
        self.assertEqual(dressing.finish_steps, ("draw", "slake", "screen", "bag"))

    def test_quick_finish_cools_and_breaks(self) -> None:
        dressing = dress_charge(self.book.source_for("chalk-four"), self.yard)
        self.assertEqual(dressing.finish_steps, ("draw", "cool", "break"))

    def test_poke_order_covers_every_layer_poke(self) -> None:
        dressing = dress_charge(self.book.source_for("marble-bank"), self.yard)
        expected = dressing.layers[0].pokes * len(dressing.layers)
        self.assertEqual(len(dressing.poke_order), expected)
        self.assertGreater(dressing.poke_order[-1][2], dressing.poke_order[0][2])

    def test_lower_layers_carry_more_stone(self) -> None:
        dressing = dress_charge(self.book.source_for("chalk-four"), self.yard)
        masses = [layer.tonnes for layer in dressing.layers]
        self.assertGreater(masses[0], masses[-1])
        self.assertGreater(dressing.nominal_tonnes, 0)
        self.assertGreater(dressing.fuel_coke, 0)

    def test_empty_ticket(self) -> None:
        with self.assertRaises(EmptyTicket):
            dress_charge("# idle\n", self.yard)
        with self.assertRaises(EmptyTicket):
            dress_charge("layers: 3\n", self.yard)
        with self.assertRaises(EmptyTicket):
            dress_charge("stone: chalk\nlayers: 0\n", self.yard)

    def test_unknown_stone(self) -> None:
        with self.assertRaises(UnknownStone):
            dress_charge("stone: gypsum\nlayers: 2\n", self.yard)


if __name__ == "__main__":
    unittest.main()
