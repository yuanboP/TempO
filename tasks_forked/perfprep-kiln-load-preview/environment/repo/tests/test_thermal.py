import unittest

from kilnworks import fixtures, thermal


class BuildKilnModelTests(unittest.TestCase):
    def test_model_covers_every_band(self):
        model = thermal.build_kiln_model(fixtures.BISQUE_ROOM)
        self.assertEqual(tuple(b for b, _ in model.response), thermal.BANDS)

    def test_model_is_stable(self):
        a = thermal.build_kiln_model(fixtures.SALT_KILN)
        b = thermal.build_kiln_model(fixtures.SALT_KILN)
        self.assertEqual(a, b)

    def test_fuel_adds_lag(self):
        electric = thermal.build_kiln_model(fixtures.BISQUE_ROOM)
        propane = thermal.build_kiln_model(fixtures.SALT_KILN)
        self.assertGreater(propane.lag_minutes, electric.lag_minutes)

    def test_small_kiln_has_lower_ceiling(self):
        model = thermal.build_kiln_model(fixtures.TEST_KILN)
        self.assertEqual(model.ceiling_c, 1240)

    def test_rate_at_picks_the_band(self):
        model = thermal.build_kiln_model(fixtures.BISQUE_ROOM)
        self.assertEqual(thermal.rate_at(model, 1205), model.response[6][1])
        self.assertEqual(thermal.band_of(1205), 1200)


if __name__ == "__main__":
    unittest.main()
