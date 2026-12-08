
import unittest

from signalbox import Berth, Signalbox, UnknownTrack
from signalbox.panel import aspect, aspects, clear
from signalbox.selection import commissioned_before, description_of, first_on


def box():
    return Signalbox([Berth("T101", "Up Main", "green", 400),
                      Berth("T102", "Down Main", "red", 400),
                      Berth("T103", "Loop", "yellow", 180)])


class TestSignalbox(unittest.TestCase):
    def test_on(self):
        self.assertEqual(box().on("T103").description, "Loop")

    def test_unknown(self):
        with self.assertRaises(UnknownTrack):
            box().on("T999")

    def test_first_commissioning_wins(self):
        b = Signalbox([Berth("T1", "first"), Berth("T1", "second")])
        self.assertEqual(b.on("T1").description, "first")

    def test_codes_and_len(self):
        self.assertEqual(box().codes(), ["T101", "T102", "T103"])
        self.assertEqual(len(box()), 3)


class TestPanel(unittest.TestCase):
    def test_aspect(self):
        self.assertEqual(aspect(box(), "T101"), "green")

    def test_aspects_skips_absent(self):
        self.assertEqual(aspects(box(), ["T101", "T999"]), {"T101": "green"})

    def test_clear(self):
        self.assertEqual(clear(box(), ["T101", "T102", "T103"]), ["T101", "T103"])


class TestSelection(unittest.TestCase):
    def test_first_on(self):
        self.assertEqual(first_on(box(), "T102").description, "Down Main")

    def test_first_on_unknown(self):
        with self.assertRaises(UnknownTrack):
            first_on(box(), "T999")

    def test_commissioned_before(self):
        self.assertEqual([b.code for b in commissioned_before(box(), "T103")],
                         ["T101", "T102"])

    def test_commissioned_before_unknown(self):
        with self.assertRaises(UnknownTrack):
            commissioned_before(box(), "T999")

    def test_description_of(self):
        self.assertEqual(description_of(box(), "T101"), "Up Main")


if __name__ == "__main__":
    unittest.main()
