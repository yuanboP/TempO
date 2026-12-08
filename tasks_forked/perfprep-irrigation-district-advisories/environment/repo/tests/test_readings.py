import unittest

from canalworks import readings, telemetry
from canalworks.fixtures import FIELD_LEVELS


class ReadingsTest(unittest.TestCase):
    def test_batch_matches_field(self):
        got = readings.readings_for(["WB-01", "WB-02"])
        self.assertEqual(got, {"WB-01": FIELD_LEVELS["WB-01"],
                               "WB-02": FIELD_LEVELS["WB-02"]})

    def test_duplicates_collapse(self):
        got = readings.readings_for(["EB-01", "EB-01"])
        self.assertEqual(list(got), ["EB-01"])

    def test_empty(self):
        self.assertEqual(readings.readings_for([]), {})

    def test_single(self):
        self.assertEqual(readings.level_at("NR-03"), FIELD_LEVELS["NR-03"])

    def test_unknown_tag(self):
        with self.assertRaises(telemetry.LinkError):
            readings.readings_for(["ZZ-99"])

    def test_freeboard(self):
        self.assertEqual(readings.freeboard(10.0, 12.25), 2.25)


if __name__ == "__main__":
    unittest.main()
