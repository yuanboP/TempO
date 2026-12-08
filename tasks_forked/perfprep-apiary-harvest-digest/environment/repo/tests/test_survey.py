import unittest

from apiary.parcels import PARCELS, band_codes
from apiary.survey import ForageSurvey

from . import fixtures


class SurveyTest(unittest.TestCase):
    def test_register_is_populated(self):
        self.assertEqual(len(PARCELS), 480)
        self.assertTrue(all(len(row) == 4 for row in PARCELS))

    def test_sweep_returns_one_code_per_point(self):
        survey = ForageSurvey()
        points = [(h.easting, h.northing) for h in fixtures.roster()]
        codes = survey.sweep(points)
        self.assertEqual(len(codes), len(points))
        known = set(band_codes())
        self.assertTrue(set(codes).issubset(known))

    def test_sweep_is_deterministic(self):
        survey = ForageSurvey()
        points = [(120, 3400), (2500, 90), (3999, 3999)]
        self.assertEqual(survey.sweep(points), survey.sweep(points))

    def test_empty_sweep(self):
        self.assertEqual(ForageSurvey().sweep([]), [])


if __name__ == "__main__":
    unittest.main()
