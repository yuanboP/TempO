import unittest

from rangebook.cards import absent_card, card_for


class CardTests(unittest.TestCase):
    def test_absent_card(self):
        self.assertEqual(absent_card("NONE"), {"code": "NONE", "present": False})

    def test_present_card_copies_fields(self):
        rec = {
            "code": "XBAR",
            "iron": "bar-over-X",
            "position": "LH",
            "earmarks": [{"ear": "L", "style": "crop"}],
            "owner": "Calder",
            "ranch": "Open A",
        }
        card = card_for(rec, "XBAR")
        self.assertEqual(card["code"], "XBAR")
        self.assertTrue(card["present"])
        self.assertEqual(card["iron"], "bar-over-X")
        self.assertEqual(card["earmarks"], [{"ear": "L", "style": "crop"}])
        card["earmarks"][0]["style"] = "split"
        self.assertEqual(rec["earmarks"][0]["style"], "crop")

    def test_missing_record_is_absent(self):
        self.assertEqual(card_for(None, "Z9"), absent_card("Z9"))
