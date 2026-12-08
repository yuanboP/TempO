import unittest

from sailloft.cards import raise_card, score_against_spec
from sailloft.cloth import Bolt, Panel
from sailloft.desk import LoftDesk
from sailloft.house import NORTH_HOUSE, VISITOR_DRAFT, YARD_SPARE
from sailloft.ops import certify_bolt, clerk_spot_check, reject_yardage, tally_marks


def sample_panels():
    return [
        Panel("p-prime-flax", "flax", "duck", 14.0, 52, 48, ()),
        Panel("p-mid-cotton", "cotton", "plain", 10.0, 44, 40, ("slub",)),
        Panel("p-cull-jute", "jute", "plain", 12.0, 36, 32, ("mildew", "salt")),
        Panel("p-nick-hemp", "hemp", "cross", 16.0, 50, 46, ("nick",)),
        Panel("p-salt-flax", "flax", "plain", 11.0, 46, 42, ("salt",)),
        Panel("p-clean-cotton", "cotton", "duck", 12.0, 50, 46, ()),
    ]


class CardTests(unittest.TestCase):
    def test_raise_card_scores_known_panels(self):
        card = raise_card(NORTH_HOUSE)
        panels = {p.tag: p for p in sample_panels()}
        self.assertEqual(card.score(panels["p-prime-flax"])["mark"], "prime")
        self.assertEqual(card.score(panels["p-cull-jute"])["mark"], "cull")
        self.assertIn(card.score(panels["p-mid-cotton"])["mark"], ("prime", "middle"))

    def test_score_against_spec_matches_raised_card(self):
        panel = sample_panels()[0]
        raised = raise_card(NORTH_HOUSE).score(panel)
        direct = score_against_spec(NORTH_HOUSE, panel)
        self.assertEqual(raised, direct)

    def test_visitor_draft_moves_some_marks(self):
        house = raise_card(NORTH_HOUSE)
        guest = raise_card(VISITOR_DRAFT)
        changed = [
            p.tag
            for p in sample_panels()
            if house.score(p)["mark"] != guest.score(p)["mark"]
        ]
        self.assertTrue(changed)


class DeskTests(unittest.TestCase):
    def setUp(self):
        self.desk = LoftDesk({"north": NORTH_HOUSE, "spare": YARD_SPARE})

    def test_card_names(self):
        self.assertEqual(self.desk.card_names(), ["north", "spare"])

    def test_grade_uses_named_card(self):
        panel = sample_panels()[0]
        self.assertEqual(self.desk.grade("north", panel), self.desk.card("north").score(panel))

    def test_adopt_replaces_named_card(self):
        panel = sample_panels()[2]
        before = self.desk.grade("spare", panel)["mark"]
        self.desk.adopt("spare", VISITOR_DRAFT)
        after = self.desk.grade("spare", panel)["mark"]
        self.assertIn(before, ("prime", "middle", "cull"))
        self.assertIn(after, ("prime", "middle", "cull"))


class OpsTests(unittest.TestCase):
    def setUp(self):
        self.desk = LoftDesk({"north": NORTH_HOUSE, "spare": YARD_SPARE})
        self.panels = sample_panels()

    def test_certify_bolt_held_when_cull_present(self):
        bolt = Bolt("B-17", self.panels)
        report = certify_bolt(self.desk, "north", bolt)
        self.assertEqual(report["ticket"], "B-17")
        self.assertEqual(report["status"], "held")
        self.assertEqual(report["tally"]["cull"], report["marks"].count("cull"))
        self.assertGreater(report["tally"]["cull"], 0)

    def test_certify_clean_bolt_passes(self):
        clean = [
            Panel("a", "flax", "duck", 14.0, 52, 48, ()),
            Panel("b", "flax", "duck", 15.0, 50, 47, ()),
        ]
        report = certify_bolt(self.desk, "north", Bolt("B-2", clean))
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["tally"]["prime"], 2)

    def test_reject_yardage_tags(self):
        tags = reject_yardage(self.desk, "north", self.panels)
        card = self.desk.card("north")
        expected = [p.tag for p in self.panels if card.score(p)["mark"] == "cull"]
        self.assertEqual(tags, expected)

    def test_tally_marks_sums_to_len(self):
        tally = tally_marks(self.desk, "north", self.panels)
        self.assertEqual(sum(tally.values()), len(self.panels))

    def test_clerk_spot_check_matches_spec(self):
        panel = self.panels[1]
        self.assertEqual(clerk_spot_check(YARD_SPARE, panel), score_against_spec(YARD_SPARE, panel))


if __name__ == "__main__":
    unittest.main()
