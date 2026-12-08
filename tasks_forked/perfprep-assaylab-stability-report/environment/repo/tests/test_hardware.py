import unittest

from assaylab import catalog, hardware


class BenchTest(unittest.TestCase):
    def setUp(self):
        hardware.BENCHES.stand_down()

    def test_calibration_is_deterministic(self):
        profile = catalog.profile("alloy-a")
        first = hardware.calibrate(profile)
        second = hardware.calibrate(profile)
        self.assertEqual(first.offset, second.offset)
        self.assertEqual(first.gain, second.gain)

    def test_profiles_differ(self):
        a = hardware.calibrate(catalog.profile("alloy-a"))
        b = hardware.calibrate(catalog.profile("alloy-b"))
        self.assertNotEqual(a.offset, b.offset)

    def test_pool_hands_back_the_same_bench(self):
        profile = catalog.profile("alloy-b")
        self.assertIs(hardware.bench_for(profile), hardware.bench_for(profile))
        self.assertEqual(hardware.BENCHES.live_names(), ["alloy-b"])

    def test_reading_uses_offset_and_gain(self):
        profile = catalog.profile("polymer-c")
        bench = hardware.calibrate(profile)
        sample = catalog.Sample("s-1", "nylon", 10.0, 10.0)
        self.assertAlmostEqual(
            bench.read(sample), (10.0 - bench.offset) * bench.gain, places=9
        )


if __name__ == "__main__":
    unittest.main()
