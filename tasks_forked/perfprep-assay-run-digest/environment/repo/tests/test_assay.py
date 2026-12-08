import unittest

from assay import (
    Reading,
    Station,
    analyte_totals,
    build_evaluator,
    calibration_context,
    evaluate_reading,
    evaluator_for,
    exceedance_rate,
    issue_certificate,
    load_schedule,
    schedule_ids,
    screen_run,
    severity,
    worst_band,
)
from assay.registry import forget
from assay.units import convert

TIDAL = Station("HK-04", "tidal", 250.0)
INLAND = Station("BR-11", "inland", 0.0)
KARST = Station("CV-02", "karst", -120.0)


class ScheduleTests(unittest.TestCase):
    def test_ids(self):
        self.assertEqual(
            schedule_ids(), ["estuary-2019", "outfall-2023", "wellfield-2021"]
        )

    def test_load_returns_a_copy(self):
        first = load_schedule("estuary-2019")
        first["analytes"] = []
        self.assertTrue(load_schedule("estuary-2019")["analytes"])


class EvaluatorTests(unittest.TestCase):
    def test_bands_ladder(self):
        evaluator = build_evaluator(load_schedule("estuary-2019"))
        context = calibration_context(INLAND)
        self.assertEqual(
            evaluator.apply(Reading("nitrate", 4.0, "mg/L"), context).band, "clear"
        )
        self.assertEqual(
            evaluator.apply(Reading("nitrate", 12.0, "mg/L"), context).band, "advisory"
        )
        self.assertEqual(
            evaluator.apply(Reading("nitrate", 40.0, "mg/L"), context).band, "action"
        )

    def test_matrix_adjustment(self):
        evaluator = build_evaluator(load_schedule("estuary-2019"))
        tidal = evaluator.apply(Reading("chloride", 300.0, "mg/L"), calibration_context(TIDAL))
        inland = evaluator.apply(Reading("chloride", 300.0, "mg/L"), calibration_context(INLAND))
        self.assertEqual(tidal.band, "clear")
        self.assertEqual(inland.band, "advisory")

    def test_unit_conversion(self):
        evaluator = build_evaluator(load_schedule("estuary-2019"))
        context = calibration_context(INLAND)
        as_ug = evaluator.apply(Reading("lead", 22.0, "ug/L"), context)
        as_mg = evaluator.apply(Reading("lead", 0.022, "mg/L"), context)
        self.assertEqual(as_ug.band, as_mg.band)
        self.assertEqual(as_ug.band, "action")

    def test_unknown_analyte(self):
        evaluator = build_evaluator(load_schedule("outfall-2023"))
        verdict = evaluator.apply(Reading("nitrate", 99.0, "mg/L"), calibration_context(INLAND))
        self.assertEqual(verdict.band, "unrated")
        self.assertFalse(verdict.exceeded)


class RegistryTests(unittest.TestCase):
    def test_same_evaluator_back(self):
        forget()
        first = evaluator_for("wellfield-2021")
        self.assertIs(first, evaluator_for("wellfield-2021"))
        forget("wellfield-2021")
        self.assertIsNot(first, evaluator_for("wellfield-2021"))


class RunTests(unittest.TestCase):
    def setUp(self):
        self.readings = [
            Reading("chloride", 480.0, "mg/L"),
            Reading("nitrate", 3.0, "mg/L"),
            Reading("lead", 61.0, "ug/L"),
            Reading("arsenic", 1.0, "ug/L"),
        ]

    def test_screen_run_order(self):
        verdicts = screen_run("estuary-2019", INLAND, self.readings)
        self.assertEqual(
            [v.band for v in verdicts], ["action", "clear", "critical", "clear"]
        )

    def test_certificate(self):
        body = issue_certificate("estuary-2019", INLAND, self.readings)
        self.assertEqual(body["breaches"], 2)
        self.assertEqual(body["band"], "critical")
        self.assertEqual(body["station"], "BR-11")

    def test_exceedance_rate(self):
        self.assertEqual(exceedance_rate("estuary-2019", INLAND, self.readings), 0.5)
        self.assertEqual(exceedance_rate("estuary-2019", INLAND, []), 0.0)

    def test_oneshot_matches_run(self):
        for reading in self.readings:
            self.assertEqual(
                evaluate_reading("estuary-2019", reading, KARST),
                screen_run("estuary-2019", KARST, [reading])[0],
            )

    def test_digest_helpers(self):
        verdicts = screen_run("estuary-2019", INLAND, self.readings)
        self.assertEqual(analyte_totals(verdicts)["chloride"], 1)
        self.assertEqual(worst_band(verdicts), "critical")
        self.assertEqual(severity("clear"), 0)


class UnitTests(unittest.TestCase):
    def test_round_trip(self):
        self.assertAlmostEqual(convert(2.5, "mg/L", "ug/L"), 2500.0)
        self.assertAlmostEqual(convert(2500.0, "ug/L", "mg/L"), 2.5)


if __name__ == "__main__":
    unittest.main()
