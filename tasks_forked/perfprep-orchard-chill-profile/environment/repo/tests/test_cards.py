import unittest

from grovekeep import fixtures
from grovekeep.cards import variety_card
from grovekeep.intake import accept_intake
from grovekeep.lookup import variety_name
from grovekeep.registry import CatalogueLink
from grovekeep.session import GroveSession


def build(count=9):
    return GroveSession(CatalogueLink(fixtures.demo_store()), fixtures.demo_blocks(count))


class CardTests(unittest.TestCase):
    def test_variety_card(self):
        session = build()
        card = variety_card(session, "AMB-11")
        self.assertEqual(card["name"], "Ambleside")
        self.assertEqual(card["chill_hours"], 900)
        self.assertEqual(card["planted_blocks"], ["B001"])

    def test_variety_name(self):
        session = build()
        self.assertEqual(variety_name(session, "KRN-09"), "Kernhollow")

    def test_intake_rejects_unknown_variety(self):
        session = build()
        result = accept_intake(session, {"variety": "XX-000", "trees": 40})
        self.assertFalse(result["accepted"])

    def test_intake_rejects_empty_order(self):
        session = build()
        result = accept_intake(session, {"variety": "AMB-11", "trees": 0})
        self.assertFalse(result["accepted"])

    def test_intake_accepts(self):
        session = build()
        result = accept_intake(session, {"variety": "ELM-27", "trees": 120})
        self.assertTrue(result["accepted"])
        self.assertEqual(result["pollen_group"], "B")


if __name__ == "__main__":
    unittest.main()
