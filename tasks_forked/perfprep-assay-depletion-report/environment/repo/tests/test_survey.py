import unittest

from benchtop.readings import counts_to_od
from benchtop.survey import blank_corrected, plate_snapshot, row_means, saturation_scan

from tests.fixtures import demo_link, demo_plate


class SurveyTest(unittest.TestCase):
    def setUp(self):
        self.plate = demo_plate()
        self.link = demo_link(self.plate)

    def test_snapshot_covers_plate(self):
        snap = plate_snapshot(self.link, self.plate)
        self.assertEqual(len(snap), len(self.plate))
        self.assertEqual(snap["A1"], counts_to_od(1000))
        self.assertEqual(snap["A2"], counts_to_od(4500))

    def test_saturation_scan(self):
        hot = saturation_scan(self.link, self.plate, 7.0)
        self.assertEqual(hot[0], "D3")
        self.assertEqual(hot[-1], "D6")

    def test_row_means(self):
        means = row_means(self.link, self.plate)
        self.assertEqual(sorted(means), [0, 1, 2, 3])
        self.assertTrue(means[0] < means[3])

    def test_blank_corrected(self):
        corrected = blank_corrected(self.link, self.plate, ["A1"])
        self.assertEqual(corrected["A1"], 0.0)
        self.assertEqual(corrected["A2"], round(counts_to_od(4500) - counts_to_od(1000), 4))

    def test_blank_required(self):
        with self.assertRaises(ValueError):
            blank_corrected(self.link, self.plate, [])

    def test_survey_matches_small_frames(self):
        tight = demo_link(self.plate, frame_limit=4)
        self.assertEqual(plate_snapshot(tight, self.plate),
                         plate_snapshot(self.link, self.plate))


if __name__ == "__main__":
    unittest.main()
