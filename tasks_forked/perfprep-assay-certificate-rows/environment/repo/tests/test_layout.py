import unittest

from assaylab.layout import Channel, Layout, UnknownChannel
from tests.fixtures import demo_layout


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.layout = demo_layout()

    def test_ordinals_cover_codes_and_aliases(self):
        ordinals = self.layout.ordinals()
        self.assertEqual(ordinals["AU"], 0)
        self.assertEqual(ordinals["CU"], 2)
        self.assertEqual(len(self.layout), 8)

    def test_position_of_accepts_alias(self):
        self.assertEqual(self.layout.position_of("copper"), 2)
        self.assertEqual(self.layout.position_of("Zn"), 5)

    def test_unknown_channel(self):
        with self.assertRaises(UnknownChannel):
            self.layout.position_of("Unobtainium")

    def test_channel_for(self):
        self.assertEqual(self.layout.channel_for("gold").unit, "g/t")

    def test_with_channel(self):
        wider = self.layout.with_channel(Channel("Mo_ppm", "ppm"))
        self.assertEqual(len(wider), 9)
        self.assertEqual(len(self.layout), 8)


if __name__ == "__main__":
    unittest.main()
