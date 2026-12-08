import unittest

from oast.floor import assemble_rail, hang_pocket, walk_rail
from oast.pocket import HopPocket


class FloorTests(unittest.TestCase):
    def test_assemble_links_along_the_rail(self):
        floor = assemble_rail(
            "east",
            [
                ("a", "Wye/2024/A1", "fuggle", 9.0, 1),
                ("b", "Wye/2024/A2", "fuggle", 9.1, 1),
                ("c", "Kentish/2024/K1", "golding", 8.8, 2),
            ],
        )
        ids = [p.pocket_id for p in walk_rail(floor)]
        self.assertEqual(ids, ["a", "b", "c"])
        self.assertEqual(floor.head.along.along.pocket_id, "c")
        self.assertIsNone(floor.head.along.along.along)

    def test_hang_appends(self):
        floor = assemble_rail("west", [("a", "Pilgrim/2021/P1", "cascade", 8.0, 5)])
        hang_pocket(floor, HopPocket("b", "Pilgrim/2021/P2", "cascade", 8.2, 5))
        self.assertEqual([p.pocket_id for p in walk_rail(floor)], ["a", "b"])

    def test_empty_floor(self):
        floor = assemble_rail("north", [])
        self.assertIsNone(floor.head)
        self.assertEqual(list(walk_rail(floor)), [])


if __name__ == "__main__":
    unittest.main()
