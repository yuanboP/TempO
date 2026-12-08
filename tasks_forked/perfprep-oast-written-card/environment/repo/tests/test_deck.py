import unittest

from oastdeck.deck import Deck
from oastdeck.errors import UnknownCard
from oastdeck.records import write_record
from tests.fixtures import lot, sample_folio


class DeckTests(unittest.TestCase):
    def setUp(self):
        self.deck = Deck(sample_folio())
        self.lot = lot("T-100")

    def test_dry_named_matches_pulled_card(self):
        record = self.deck.dry_named("cascade-late", self.lot)
        card = self.deck.pull_card("cascade-late")
        self.assertEqual(record, write_record(card, self.lot))

    def test_sample_and_reprint_use_same_card(self):
        sample = self.deck.sample_named("cluster-early", self.lot)
        reprint = self.deck.reprint_named("cluster-early", self.lot)
        self.assertEqual(sample["ticket_no"], "T-100")
        self.assertTrue(any("T-100" in line for line in reprint))
        self.assertEqual(sample["peak_c"], self.deck.peak_named("cluster-early"))

    def test_hours_and_air(self):
        self.assertGreater(self.deck.hours_named("fuggle-gentle"), 0)
        self.assertEqual(self.deck.air_named("cluster-early"), 22)

    def test_unknown_name(self):
        with self.assertRaises(UnknownCard):
            self.deck.dry_named("no-such", self.lot)

    def test_put_then_dry(self):
        self.deck.folio.put("night-run", "hold 3 at 57\nair 24")
        first = self.deck.dry_named("night-run", lot("T-201"))
        second = self.deck.dry_named("night-run", lot("T-202"))
        self.assertEqual(first.hours, second.hours)
        self.assertEqual(first.peak_c, second.peak_c)
        self.assertEqual(first.air_pct, 24)
