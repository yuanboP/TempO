import unittest

from shedmill.floor import WeavingFloor
from shedmill.recipes import STOCK, TABBY
from shedmill.swatch import paint_face
from shedmill.vault import DraftVault


def stocked_floor() -> WeavingFloor:
    vault = DraftVault()
    for name, source in STOCK.items():
        vault.catalog(name, source)
    return WeavingFloor(vault)


class FloorTests(unittest.TestCase):
    def test_tabby_alternates_warp_and_weft(self):
        floor = stocked_floor()
        row = floor.throw("tabby", "madder")
        # pick 0 uses treadle 1, which lifts shaft 1: odd ends (1-based) show warp
        self.assertEqual(row["treadle"], 1)
        self.assertEqual(
            row["face"],
            ["cream", "madder", "cream", "madder", "cream", "madder", "cream", "madder"],
        )

    def test_second_pick_lifts_the_other_shaft(self):
        floor = stocked_floor()
        floor.throw("tabby", "madder")
        row = floor.throw("tabby", "madder")
        self.assertEqual(row["treadle"], 2)
        self.assertEqual(
            row["face"],
            ["madder", "navy", "madder", "navy", "madder", "navy", "madder", "navy"],
        )

    def test_weave_matches_paint_face_on_the_vault_draft(self):
        floor = stocked_floor()
        wefts = ["indigo", "gold", "indigo", "gold"]
        woven = floor.weave("herringbone", wefts)
        painted = paint_face(floor.vault.lookup("herringbone"), wefts)
        self.assertEqual(woven, painted)

    def test_cut_clears_the_cloth(self):
        floor = stocked_floor()
        floor.weave("tabby", ["navy", "navy"])
        piece = floor.cut()
        self.assertEqual(len(piece), 2)
        self.assertEqual(floor.cloth, [])
        row = floor.throw("tabby", "black")
        self.assertEqual(row["pick"], 0)

    def test_stock_names_are_on_the_floor(self):
        floor = stocked_floor()
        self.assertEqual(set(floor.vault.names()), set(STOCK))
        for name in STOCK:
            row = floor.throw(name, "black")
            self.assertEqual(len(row["face"]), floor.vault.lookup(name).ends)

    def test_paint_face_uses_the_catalogued_object(self):
        vault = DraftVault()
        draft = vault.catalog("tabby", TABBY)
        rows = paint_face(draft, ["woad"])
        self.assertEqual(rows[0]["weft"], "woad")
        self.assertEqual(len(rows[0]["face"]), 8)


if __name__ == "__main__":
    unittest.main()
