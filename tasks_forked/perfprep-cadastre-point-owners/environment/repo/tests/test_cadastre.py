
import unittest

from cadastre import Atlas, Outside, Region
from cadastre.ownership import owned_by, owner_at, parcel_at
from cadastre.survey import count_regions, deepest, scan


def atlas():
    root = Region("shire", 0, 100, "crown")
    north = root.nest(Region("north", 0, 50, "abbey"))
    south = root.nest(Region("south", 50, 100, "manor"))
    north.nest(Region("north-farm", 10, 20, "hobbs"))
    south.nest(Region("south-mill", 60, 65, "wray"))
    return Atlas(root)


class TestRegion(unittest.TestCase):
    def test_contains(self):
        r = Region("r", 10, 20, "x")
        self.assertTrue(r.contains(10))
        self.assertFalse(r.contains(20))

    def test_width(self):
        self.assertEqual(Region("r", 10, 20, "x").width(), 10)


class TestAtlas(unittest.TestCase):
    def test_locate_descends(self):
        self.assertEqual(atlas().locate(15).name, "north-farm")

    def test_locate_stops_where_it_must(self):
        self.assertEqual(atlas().locate(30).name, "north")

    def test_outside(self):
        with self.assertRaises(Outside):
            atlas().locate(500)

    def test_holds(self):
        self.assertTrue(atlas().holds(0))
        self.assertFalse(atlas().holds(-1))


class TestOwnership(unittest.TestCase):
    def test_owner_at(self):
        self.assertEqual(owner_at(atlas(), 62), "wray")

    def test_parcel_at(self):
        self.assertEqual(parcel_at(atlas(), 62), "south-mill")

    def test_owned_by(self):
        self.assertEqual(owned_by(atlas(), [15, 30, 500], "hobbs"), [15])


class TestSurvey(unittest.TestCase):
    def test_scan_is_parents_first(self):
        self.assertEqual(next(iter(scan(atlas()))).name, "shire")

    def test_count(self):
        self.assertEqual(count_regions(atlas()), 5)

    def test_deepest(self):
        self.assertEqual(deepest(atlas()).name, "south-mill")


if __name__ == "__main__":
    unittest.main()
