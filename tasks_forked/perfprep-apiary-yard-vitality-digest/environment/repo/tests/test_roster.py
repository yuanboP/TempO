import unittest

from apiary.roster import frame_load, frame_pressure, needs_super
from apiary.model import Hive, Reading

from .helpers import SMALL, build


class RosterTest(unittest.TestCase):
    def test_frame_load(self):
        self.assertEqual(frame_load(Reading("x", 34.0, 55.0, 22.0), Hive("x", 10, 2023)), 2.2)

    def test_frame_pressure(self):
        yard, session = build(SMALL)
        self.assertEqual(frame_pressure(session, yard), {"h-01": 2.2, "h-02": 0.4, "h-03": 1.5})

    def test_needs_super(self):
        yard, session = build(SMALL)
        self.assertEqual(needs_super(session, yard), ["h-01"])


if __name__ == "__main__":
    unittest.main()
