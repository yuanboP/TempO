import unittest

from oastdeck.cards import transcribe_card
from oastdeck.errors import MalformedCard


class TranscribeTests(unittest.TestCase):
    def test_hold_and_air(self):
        card = transcribe_card("hold 2 at 60\nair 30")
        self.assertEqual(card.air_pct, 30)
        self.assertEqual(len(card.stages), 1)
        self.assertEqual(card.stages[0].kind, "hold")
        self.assertAlmostEqual(card.peak_c, 60)
        self.assertAlmostEqual(card.duration_h, 2.0)

    def test_ramp_changes_peak(self):
        card = transcribe_card("hold 1 at 40\nramp 1 to 70")
        self.assertAlmostEqual(card.peak_c, 70)
        self.assertAlmostEqual(card.duration_h, 2.0)
        self.assertGreater(card.setpoints[-1], card.setpoints[0])

    def test_comments_and_blanks(self):
        card = transcribe_card("# night load\n\nhold 1 at 55\n# done\n")
        self.assertEqual(len(card.stages), 1)
        self.assertEqual(card.air_pct, 20)

    def test_rejects_empty(self):
        with self.assertRaises(MalformedCard):
            transcribe_card("   \n# only comments")

    def test_rejects_bad_verb(self):
        with self.assertRaises(MalformedCard):
            transcribe_card("soak 2 at 60")

    def test_rejects_second_air(self):
        with self.assertRaises(MalformedCard):
            transcribe_card("hold 1 at 55\nair 20\nair 30")

    def test_rejects_temp_range(self):
        with self.assertRaises(MalformedCard):
            transcribe_card("hold 1 at 120")
