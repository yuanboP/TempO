import unittest

from tariff import Engine, Registry, UnknownSchedule


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = Engine()

    def test_known_schedules(self):
        self.assertEqual(
            self.engine.known(), ["ELECTRONICS", "GARMENTS", "SPIRITS"])

    def test_assess_uses_base(self):
        result = self.engine.assess(
            "ELECTRONICS", {"declared_value": 1000, "contains_battery": "no"})
        self.assertEqual(result.duty, 40.0)

    def test_assess_applies_surcharge(self):
        result = self.engine.assess(
            "ELECTRONICS", {"declared_value": 1000, "contains_battery": "yes"})
        self.assertEqual(result.duty, 70.0)

    def test_preferential_origin(self):
        result = self.engine.assess(
            "GARMENTS", {"declared_value": 800, "origin": "KR"})
        self.assertEqual(result.rate, 0.0)

    def test_cap(self):
        result = self.engine.assess(
            "SPIRITS", {"declared_value": 90000, "origin": "US", "litres": 2,
                        "abv": 12})
        self.assertEqual(result.duty, 4000.0)

    def test_assess_all_matches_assess(self):
        rows = [{"declared_value": v, "origin": "US"} for v in (10, 20, 30)]
        many = self.engine.assess_all("GARMENTS", rows)
        one = [self.engine.assess("GARMENTS", row) for row in rows]
        self.assertEqual([a.as_dict() for a in many],
                         [a.as_dict() for a in one])

    def test_unknown_schedule(self):
        with self.assertRaises(UnknownSchedule):
            self.engine.assess("HATS", {})

    def test_resident_after_use(self):
        self.assertEqual(self.engine.resident(), [])
        self.engine.assess("GARMENTS", {"declared_value": 1, "origin": "US"})
        self.assertEqual(self.engine.resident(), ["GARMENTS"])

    def test_forget(self):
        self.engine.assess("GARMENTS", {"declared_value": 1, "origin": "US"})
        self.engine.forget("GARMENTS")
        self.assertEqual(self.engine.resident(), [])

    def test_custom_registry(self):
        registry = Registry({"FLAT": "schedule FLAT\nbase 5.0%"})
        engine = Engine(registry)
        self.assertEqual(
            engine.assess("FLAT", {"declared_value": 100}).duty, 5.0)

    def test_fields_used(self):
        self.assertEqual(
            self.engine.fields_used("ELECTRONICS"),
            ["contains_battery", "declared_value"])

    def test_rate_card(self):
        samples = [{"origin": "KR", "declared_value": 10},
                   {"origin": "CN", "declared_value": 10}]
        self.assertEqual(
            self.engine.rate_card("GARMENTS", samples),
            {"KR": 0.0, "CN": 16.0})


if __name__ == "__main__":
    unittest.main()
