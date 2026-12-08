import unittest

from aviary.desk import amend_handler, dictate, log_single

from .helpers import bad_entry, entry, fresh_station


class DeskTests(unittest.TestCase):
    def setUp(self):
        self.station = fresh_station("SPURN")

    def test_good_record_is_lodged(self):
        result = log_single(self.station, entry(1))
        self.assertEqual(result["state"], "lodged")
        self.assertEqual(result["note"], "")

    def test_bad_record_is_rejected_without_raising(self):
        result = log_single(self.station, bad_entry(2))
        self.assertEqual(result["state"], "rejected")
        self.assertIsNone(result["reference"])
        self.assertIn("malformed ring", result["note"])

    def test_stray_line_is_rejected(self):
        result = log_single(self.station, "gibberish")
        self.assertEqual(result["state"], "rejected")

    def test_amend_handler_copies(self):
        original = entry(3)
        amended = amend_handler(original, "ajb")
        self.assertEqual(amended["handler"], "ajb")
        self.assertEqual(original["handler"], "kmr")

    def test_dictate(self):
        result = dictate(self.station, "GB-4400123", "erirub", "spurn", 200,
                         "ajb")
        self.assertEqual(result["state"], "lodged")
        stored = self.station.retrieve(result["reference"])
        self.assertEqual(stored["species"], "ERIRUB")
        self.assertEqual(stored["site"], "SPURN")


if __name__ == "__main__":
    unittest.main()
