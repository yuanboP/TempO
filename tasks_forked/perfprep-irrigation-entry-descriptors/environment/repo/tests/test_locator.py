import unittest

from sluice.locator import Locator, LocatorError, compose


class LocatorTest(unittest.TestCase):
    def test_round_trip(self):
        text = compose("h3", "north", 7, 12, "c")
        locator = Locator.from_text(text)
        self.assertEqual(locator.district, "H3")
        self.assertEqual(locator.branch, "NORTH")
        self.assertEqual(locator.lateral, 7)
        self.assertEqual(locator.gate, 12)
        self.assertEqual(locator.service_class, "c")

    def test_whitespace_is_trimmed(self):
        text = compose("b1", "east", 2, 3, "r")
        self.assertEqual(Locator.from_text("  " + text + " "), Locator.from_text(text))

    def test_bad_check_segment(self):
        text = compose("b1", "east", 2, 3, "r")
        broken = text[:-1] + ("0" if text[-1] != "0" else "1")
        with self.assertRaises(LocatorError):
            Locator.from_text(broken)

    def test_missing_check(self):
        with self.assertRaises(LocatorError):
            Locator.from_text("B1.EAST/lat-2/gate-3")

    def test_unknown_service_class(self):
        with self.assertRaises(LocatorError):
            compose("b1", "east", 2, 3, "z")


if __name__ == "__main__":
    unittest.main()
