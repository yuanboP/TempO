import unittest

from liftplan.crates import Crate
from liftplan.manifest import crate_card, manifest_lines, render_manifest
from liftplan.plan import LiftPlan

from tests.fixtures import sample_assembly


class RenderManifestTest(unittest.TestCase):
    def setUp(self):
        self.plan = LiftPlan(sample_assembly(), rig_capacity_kg=900.0)
        self.rows = render_manifest(self.plan)

    def test_one_row_per_crate(self):
        self.assertEqual(len(self.rows), 4)

    def test_order_is_outermost_first(self):
        self.assertEqual([r["tag"] for r in self.rows],
                         ["skid-a", "motor-box", "spares", "tool-tray"])

    def test_required_keys(self):
        for row in self.rows:
            for key in ("tag", "parent", "depth", "net_kg", "sling"):
                self.assertIn(key, row)

    def test_net_kg(self):
        by_tag = {r["tag"]: r for r in self.rows}
        self.assertEqual(by_tag["motor-box"]["net_kg"], 400.0)
        self.assertEqual(by_tag["tool-tray"]["net_kg"], 20.0)

    def test_parent_and_depth(self):
        by_tag = {r["tag"]: r for r in self.rows}
        self.assertIsNone(by_tag["skid-a"]["parent"])
        self.assertEqual(by_tag["tool-tray"]["parent"], "spares")
        self.assertEqual(by_tag["tool-tray"]["depth"], 2)

    def test_sling_reflects_rolled_mass(self):
        by_tag = {r["tag"]: r for r in self.rows}
        self.assertEqual(by_tag["skid-a"]["sling"], "webbing-round")


class ManifestLinesTest(unittest.TestCase):
    def test_indents_by_depth(self):
        plan = LiftPlan(sample_assembly())
        lines = manifest_lines(plan)
        self.assertEqual(len(lines), 4)
        self.assertTrue(lines[0].startswith("skid-a"))
        self.assertTrue(lines[3].startswith("    tool-tray"))


class CrateCardTest(unittest.TestCase):
    def test_card_for_loose_crate(self):
        card = crate_card(sample_assembly())
        self.assertEqual(card["tag"], "skid-a")
        self.assertEqual(card["gross_kg"], 500.0)
        self.assertEqual(card["nested"], 2)

    def test_card_for_bare_crate(self):
        card = crate_card(Crate("bare", tare_kg=4.25))
        self.assertEqual(card["gross_kg"], 4.25)
        self.assertEqual(card["nested"], 0)


if __name__ == "__main__":
    unittest.main()
