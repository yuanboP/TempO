import unittest

from cadastre.fixtures import sample_folios, sample_survey
from cadastre.lookup import describe_parcel, holder_of
from cadastre.registry import ParcelRegistry
from cadastre.roll import build_band_roll, build_holder_roll, build_vacancy_roll
from cadastre.survey import Hold, Survey, SurveyEntry
from cadastre.transport import RegisterLink


def small_registry():
    folios = {
        "PL-1000": {"holder": "Ashgrove Trust", "band_code": "A", "status": "active", "area_sqm": 500},
        "PL-1001": {"holder": "Beckway Estate", "band_code": "R", "status": "active", "area_sqm": 620},
        "PL-1002": {"holder": "Corran Holdings", "band_code": "A", "status": "vacated", "area_sqm": 700},
        "PL-1003": {"holder": "Dunmore Farms", "band_code": "M", "status": "active", "area_sqm": 810},
    }
    return ParcelRegistry(RegisterLink(folios))


def small_survey():
    return Survey(
        "SV-TEST",
        [
            SurveyEntry("PL-1000", holds=[Hold("mortgage", 1200)]),
            SurveyEntry("PL-1001", holds=[]),
            SurveyEntry("PL-1002", holds=[Hold("caveat", 90)]),
            SurveyEntry("PL-1003", withdrawn=True, holds=[Hold("mortgage", 5000)]),
        ],
    )


class RollTest(unittest.TestCase):
    def test_holder_roll_skips_withdrawn_and_vacated(self):
        rows = build_holder_roll(small_registry(), small_survey())
        self.assertEqual(
            rows,
            [
                {"code": "PL-1000", "holder": "Ashgrove Trust"},
                {"code": "PL-1001", "holder": "Beckway Estate"},
            ],
        )

    def test_band_roll(self):
        rows = build_band_roll(small_registry(), small_survey())
        self.assertEqual(
            rows,
            [
                {"band": "agricultural", "area_sqm": 500},
                {"band": "residential", "area_sqm": 620},
            ],
        )

    def test_vacancy_roll(self):
        self.assertEqual(build_vacancy_roll(small_registry(), small_survey()), ["PL-1002"])

    def test_survey_standing(self):
        self.assertEqual(len(small_survey().standing()), 3)

    def test_rolls_over_sample_data(self):
        registry = ParcelRegistry(RegisterLink(sample_folios()))
        survey = sample_survey()
        self.assertEqual(len(build_holder_roll(registry, survey)), 40)
        self.assertEqual(len(build_band_roll(registry, survey)), 4)


class LookupTest(unittest.TestCase):
    def test_describe(self):
        self.assertEqual(
            describe_parcel(small_registry(), "PL-1001"),
            "PL-1001 / Beckway Estate / residential / 620 sqm",
        )

    def test_holder_of(self):
        self.assertEqual(holder_of(small_registry(), "PL-1003"), "Dunmore Farms")


if __name__ == "__main__":
    unittest.main()
