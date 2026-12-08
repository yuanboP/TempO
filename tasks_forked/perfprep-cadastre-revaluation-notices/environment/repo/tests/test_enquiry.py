import unittest

from cadastre import enquiry
from cadastre.fixtures import sample_roll
from cadastre.query import band_for


class EnquiryTests(unittest.TestCase):
    def test_band_for_matches_the_roll_index(self):
        roll = sample_roll()
        index = roll.index()
        for parcel in roll.parcels[:10]:
            self.assertEqual(band_for(roll, parcel), index.label_of(parcel.pid))

    def test_answer_mentions_pid_and_band(self):
        roll = sample_roll()
        parcel = roll.parcels[4]
        text = enquiry.answer(roll, parcel)
        self.assertIn(parcel.pid, text)
        self.assertIn("band {0}".format(roll.index().label_of(parcel.pid)), text)

    def test_answer_by_pid(self):
        roll = sample_roll()
        pid = roll.parcels[9].pid
        self.assertEqual(enquiry.answer_by_pid(roll, pid), enquiry.answer(roll, roll.parcel(pid)))


if __name__ == "__main__":
    unittest.main()
