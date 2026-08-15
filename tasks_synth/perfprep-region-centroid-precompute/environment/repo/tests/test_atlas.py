
import unittest

from geoindex import Atlas, Region, UnknownRegion, load_atlas
from geoindex.labels import label_for, label_positions


def square(name, x, y, size=10):
    return (name, [(x, y), (x + size, y), (x + size, y + size), (x, y + size)])


def build():
    return load_atlas([square("west", 0, 0), square("east", 20, 0), square("north", 0, 20)])


class TestAtlas(unittest.TestCase):
    def test_bounding_box_of_all(self):
        self.assertEqual(build().bounding_box_of_all(), (0, 0, 30, 30))

    def test_containing(self):
        a = build()
        self.assertEqual([r.name for r in a.containing((1, 1))], ["west"])
        self.assertEqual(a.containing((100, 100)), [])

    def test_span_between(self):
        self.assertEqual(build().span_between("west", "east"), 20.0)

    def test_unknown_region(self):
        with self.assertRaises(UnknownRegion):
            build().region_named("nowhere")

    def test_labels(self):
        a = build()
        self.assertEqual(label_for(a, "west"), (5.0, 5.0))
        self.assertEqual([name for name, _ in label_positions(a)], a.names())

    def test_region_carries_its_box(self):
        name, polygon = square("solo", 0, 0)
        self.assertEqual(Region(name, polygon).bbox, (0, 0, 10, 10))


if __name__ == "__main__":
    unittest.main()
