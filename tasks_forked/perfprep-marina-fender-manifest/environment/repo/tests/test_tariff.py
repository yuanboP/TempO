import unittest

from marina.classes import ClassRegister
from marina.harbour import evening_run
from marina.lookup import describe_class
from marina.tariff import nightly_charges, takings
from marina.vessels import from_rows

FLEET = from_rows([
    ("Aldis", "sloop-24", 7.3, 2.6, 1.4),
    ("Brindle", "cat-38", 11.6, 6.2, 1.1),
    ("Cormorant", "launch-52", 15.8, 4.4, 1.6),
])


class TariffTest(unittest.TestCase):
    def test_multihull_pays_more_per_metre(self):
        charges = nightly_charges(FLEET, ClassRegister())
        self.assertGreater(charges["Brindle"], charges["Aldis"])

    def test_takings_are_the_sum(self):
        register = ClassRegister()
        charges = nightly_charges(FLEET, register)
        self.assertAlmostEqual(takings(FLEET, register), round(sum(charges.values()), 2))

    def test_evening_run_reports_everything(self):
        report = evening_run(FLEET)
        self.assertEqual(sorted(report), ["berths", "charges", "spare", "takings"])
        self.assertEqual(sorted(report["charges"]), ["Aldis", "Brindle", "Cormorant"])

    def test_desk_description(self):
        line = describe_class("trawler-40")
        self.assertIn("motor hull", line)
        self.assertIn("high cleat", line)


if __name__ == "__main__":
    unittest.main()
