import unittest

from aviary.schemes import SchemeError, check_entry, common_name

from .helpers import entry


class CheckEntryTests(unittest.TestCase):
    def test_normalises_case_and_whitespace(self):
        checked = check_entry({"ring": " gb-4400001 ", "species": "parmaj",
                               "site": " holt ", "day": "12",
                               "handler": " KMR "})
        self.assertEqual(checked["ring"], "GB-4400001")
        self.assertEqual(checked["species"], "PARMAJ")
        self.assertEqual(checked["site"], "HOLT")
        self.assertEqual(checked["day"], 12)
        self.assertEqual(checked["handler"], "kmr")

    def test_defaults_age_to_four(self):
        self.assertEqual(check_entry(entry(1))["age"], "4")

    def test_rejects_malformed_ring(self):
        with self.assertRaises(SchemeError):
            check_entry(entry(2, ring="GB44001"))

    def test_rejects_unknown_species(self):
        with self.assertRaises(SchemeError):
            check_entry(entry(3, species="XXXXXX"))

    def test_rejects_day_outside_season(self):
        with self.assertRaises(SchemeError):
            check_entry(entry(4, day=400))

    def test_rejects_missing_field(self):
        record = entry(5)
        del record["site"]
        with self.assertRaises(SchemeError):
            check_entry(record)

    def test_rejects_bad_age_code(self):
        with self.assertRaises(SchemeError):
            check_entry(entry(6, age="9"))

    def test_common_name(self):
        self.assertEqual(common_name("erirub"), "Robin")
        self.assertEqual(common_name("ZZZZZZ"), "unknown")


if __name__ == "__main__":
    unittest.main()
