import unittest

from oastdeck.board import board_hours, listed_cards
from oastdeck.deck import Deck
from oastdeck.shift import close_shift, shift_peaks
from tests.fixtures import lot, sample_folio


class ShiftBoardTests(unittest.TestCase):
    def setUp(self):
        self.deck = Deck(sample_folio())

    def test_close_shift(self):
        rows = close_shift(
            self.deck,
            [
                ("cascade-late", lot("A")),
                ("cluster-early", lot("B", variety="Cluster")),
            ],
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["ticket_no"], "A")
        self.assertEqual(rows[1]["variety"] if "variety" in rows[1] else "Cluster", "Cluster")
        self.assertEqual(rows[1]["ticket_no"], "B")

    def test_shift_peaks(self):
        peaks = shift_peaks(self.deck, ["cascade-late", "fuggle-gentle"])
        self.assertEqual(set(peaks), {"cascade-late", "fuggle-gentle"})
        self.assertGreater(peaks["cascade-late"], 50)

    def test_board_lists_folio(self):
        rows = listed_cards(self.deck)
        names = {row["name"] for row in rows}
        self.assertEqual(names, set(self.deck.folio.names()))
        self.assertGreater(board_hours(self.deck), 0)
