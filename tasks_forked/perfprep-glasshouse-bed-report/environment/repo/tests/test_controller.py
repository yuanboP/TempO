import unittest

from glasshouse.controller import Controller
from glasshouse.estate import build_registry
from glasshouse.manifolds import UnknownBed, UnknownZone


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.controller = Controller(build_registry())

    def tearDown(self):
        self.controller.shutdown()

    def test_sample_zone(self):
        sample = self.controller.sample_zone("z001")
        self.assertEqual(sample.zone_id, "z001")
        self.assertTrue(0 <= sample.moisture <= 100)

    def test_probe_matches_sample(self):
        self.assertEqual(
            self.controller.probe("z005").moisture,
            self.controller.sample_zone("z005").moisture,
        )

    def test_zone_reading_shape(self):
        reading = self.controller.zone_reading("z007")
        self.assertEqual(reading.zone_id, "z007")
        self.assertTrue(0 <= reading.position <= 100)

    def test_open_and_close(self):
        self.controller.open_zone("z002", 55)
        self.assertEqual(self.controller.zone_reading("z002").position, 55)
        self.controller.close_zone("z002")
        self.assertEqual(self.controller.zone_reading("z002").position, 0)

    def test_self_test_walks_every_tap(self):
        self.assertEqual(len(self.controller.self_test("m-d")), 8)

    def test_unknown_zone(self):
        with self.assertRaises(UnknownZone):
            self.controller.sample_zone("nope")

    def test_unknown_bed(self):
        with self.assertRaises(UnknownBed):
            self.controller.registry.zones_in("nope")


if __name__ == "__main__":
    unittest.main()
