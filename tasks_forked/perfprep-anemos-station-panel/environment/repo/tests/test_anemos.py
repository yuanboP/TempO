
import unittest

from anemos import Link, NoSuchGauge
from anemos.dashboard import gauge, summarise, tile
from anemos.readings import coverage, latest, readings


def link():
    return Link({"wind": [3.0, 5.0, 4.0], "rain": [0.0, 1.5], "temp": []})


class TestLink(unittest.TestCase):
    def test_ask(self):
        self.assertEqual(link().ask("rain"), [0.0, 1.5])

    def test_missing(self):
        with self.assertRaises(NoSuchGauge):
            link().ask("nope")

    def test_exchange_leaves_out_what_is_not_reported(self):
        got = link().exchange(["wind", "nope"])
        self.assertEqual(sorted(got), ["wind"])

    def test_gauges(self):
        self.assertEqual(sorted(link().gauges()), ["rain", "temp", "wind"])


class TestReadings(unittest.TestCase):
    def test_readings(self):
        self.assertEqual(readings(link(), ["wind", "nope"])["wind"], [3.0, 5.0, 4.0])

    def test_coverage(self):
        self.assertEqual(coverage(link(), ["wind", "nope", "rain"]), ["wind", "rain"])

    def test_latest(self):
        self.assertEqual(latest(link(), ["wind", "temp"]), {"wind": 4.0})


class TestDashboard(unittest.TestCase):
    def test_gauge(self):
        self.assertEqual(gauge(link(), "wind"), [3.0, 5.0, 4.0])

    def test_summarise(self):
        self.assertEqual(summarise([1.0, 3.0]), {"n": 2, "mean": 2.0, "peak": 3.0})

    def test_summarise_empty(self):
        self.assertEqual(summarise([]), {"n": 0, "mean": None, "peak": None})

    def test_tile(self):
        self.assertEqual(tile(link(), "rain")["n"], 2)
        self.assertIsNone(tile(link(), "nope"))


if __name__ == "__main__":
    unittest.main()
