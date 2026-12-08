import unittest

from apiary.alerts import alarming_hives, hive_alarm, reading_flags, yard_alarms
from apiary.model import Reading

from .helpers import SMALL, build


class AlertTest(unittest.TestCase):
    def test_reading_flags(self):
        self.assertEqual(reading_flags(Reading("x", 30.0, 88.0, 4.0)), ["chill", "damp", "light"])
        self.assertEqual(reading_flags(Reading("x", 34.5, 55.0, 20.0)), [])

    def test_hive_alarm(self):
        yard, session = build(SMALL)
        self.assertEqual(hive_alarm(session, yard.hive("h-02")), ["chill", "damp", "light"])

    def test_yard_alarms(self):
        yard, session = build(SMALL)
        self.assertEqual(
            yard_alarms(session, yard),
            {"h-01": [], "h-02": ["chill", "damp", "light"], "h-03": []},
        )

    def test_alarming_hives(self):
        yard, session = build(SMALL)
        self.assertEqual(alarming_hives(session, yard), ["h-02"])


if __name__ == "__main__":
    unittest.main()
