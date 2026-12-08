import unittest

from cellarworks import (
    BlendPlanner,
    CaskRegistry,
    CaskSnapshot,
    Rack,
    RackPlanner,
    VaultLedger,
)
from cellarworks.fixtures import demo_lines
from cellarworks.reports import cask_sheet, rack_sheet
from cellarworks.vault import LedgerError


def build():
    vault = VaultLedger(demo_lines(24))
    registry = CaskRegistry(vault)
    return vault, registry, registry.snapshot()


class VaultTest(unittest.TestCase):
    def test_reads_every_cask(self):
        vault, _, _ = build()
        records = vault.read_all()
        self.assertEqual(len(records), 24)
        self.assertEqual(records["CK-100"].cooperage, "Bergeron")
        self.assertEqual(len(records["CK-100"].curve), 6)

    def test_comments_are_skipped(self):
        vault = VaultLedger(["# nothing here", "", "  "])
        self.assertEqual(vault.read_all(), {})

    def test_malformed_line(self):
        vault = VaultLedger(["CK-1|House|2001|58.0|1.0"])
        with self.assertRaises(LedgerError):
            vault.read_all()


class SnapshotTest(unittest.TestCase):
    def test_profile_and_curve(self):
        _, _, snap = build()
        self.assertEqual(len(snap), 24)
        self.assertIn("CK-105", snap)
        profile = snap.profile("CK-105")
        self.assertAlmostEqual(profile.strength, 58.0 + 5 * 0.35, places=6)
        self.assertEqual(len(snap.curve("CK-105")), 6)

    def test_unknown_cask(self):
        _, _, snap = build()
        self.assertIsNone(snap.profile("CK-999"))
        self.assertEqual(snap.curve("CK-999"), [])
        self.assertIsNone(snap.cooperage("CK-999"))

    def test_snapshot_is_detached(self):
        vault, registry, snap = build()
        vault.add_line("CK-900|Vallen|2004|60.00|1.00|5|0.5,0.5")
        self.assertNotIn("CK-900", snap)
        self.assertIn("CK-900", registry.snapshot())


class RegistryTest(unittest.TestCase):
    def test_dossier(self):
        _, registry, _ = build()
        dossier = registry.dossier("CK-102")
        self.assertEqual(dossier.code, "CK-102")
        self.assertEqual(dossier.oak_index, 5)
        self.assertIsNone(registry.dossier("CK-999"))

    def test_codes_and_held(self):
        _, registry, _ = build()
        self.assertEqual(registry.codes()[0], "CK-100")
        self.assertTrue(registry.held("CK-110"))
        self.assertFalse(registry.held("CK-999"))


class RackingTest(unittest.TestCase):
    def rack(self):
        return Rack(name="north", codes=["CK-%03d" % (100 + i) for i in range(10)],
                    tolerance=4.0, seasons=4, aisle="B")

    def test_rotation_order(self):
        _, registry, snap = build()
        planner = RackPlanner(registry, snap)
        order = planner.rotation_order(self.rack())
        self.assertEqual(len(order), 10)
        self.assertEqual(order[0], "CK-106")

    def test_rotation_skips_unknown(self):
        _, registry, snap = build()
        planner = RackPlanner(registry, snap)
        rack = self.rack()
        rack.codes.append("CK-999")
        self.assertEqual(len(planner.rotation_order(rack)), 10)

    def test_settle_days(self):
        _, registry, snap = build()
        planner = RackPlanner(registry, snap)
        days = planner.settle_days(self.rack())
        self.assertEqual(len(days), 10)
        for value in days.values():
            self.assertGreaterEqual(value, 21)

    def test_refresh_picks_up_new_casks(self):
        vault, registry, snap = build()
        planner = RackPlanner(registry, snap)
        vault.add_line("CK-901|Vallen|2004|60.00|1.00|5|0.5,0.5")
        self.assertNotIn("CK-901", planner.snapshot)
        planner.refresh()
        self.assertIn("CK-901", planner.snapshot)

    def test_aisle_label(self):
        _, registry, snap = build()
        planner = RackPlanner(registry, snap)
        self.assertEqual(planner.aisle_label(self.rack()), "B-north")


class BlendingTest(unittest.TestCase):
    def test_vatting_strength(self):
        _, _, snap = build()
        blender = BlendPlanner(snap)
        value = blender.vatting_strength(["CK-100", "CK-101", "CK-999"])
        self.assertAlmostEqual(value, round((58.0 + 58.35) / 2, 3), places=6)

    def test_marry_sorted(self):
        _, _, snap = build()
        blender = BlendPlanner(snap)
        married = blender.marry(["CK-100", "CK-101", "CK-102"])
        self.assertEqual(len(married), 3)
        self.assertGreaterEqual(married[0][1], married[-1][1])

    def test_oak_spread(self):
        _, _, snap = build()
        blender = BlendPlanner(snap)
        self.assertEqual(blender.oak_spread(["CK-100", "CK-103"]), 3)
        self.assertEqual(blender.oak_spread(["CK-999"]), 0)


class ReportsTest(unittest.TestCase):
    def test_cask_sheet(self):
        _, registry, _ = build()
        sheet = cask_sheet(registry, "CK-100")
        self.assertIn("CK-100", sheet)
        self.assertIn("Bergeron", sheet)
        self.assertEqual(cask_sheet(registry, "CK-999"), "cask CK-999: not held")

    def test_rack_sheet(self):
        _, registry, snap = build()
        planner = RackPlanner(registry, snap)
        rack = Rack(name="south", codes=["CK-100", "CK-101"], tolerance=1.0)
        sheet = rack_sheet(planner, rack)
        self.assertIn("A-south", sheet)
        self.assertIn("CK-100", sheet)


class SnapshotObjectTest(unittest.TestCase):
    def test_direct_construction(self):
        vault = VaultLedger(demo_lines(3))
        snap = CaskSnapshot(vault.read_all())
        self.assertEqual(snap.codes(), ["CK-100", "CK-101", "CK-102"])


if __name__ == "__main__":
    unittest.main()
