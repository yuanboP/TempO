import unittest

from chandler.balance import channel_balance, hottest_family
from chandler.errors import UnknownTint
from chandler.fixtures import house_rig
from chandler.patch import patch_report
from chandler.preview import fade_ramp


class SheetTest(unittest.TestCase):
    def setUp(self):
        self.rig = house_rig("tungsten-halogen")

    def test_patch_report(self):
        rows = patch_report(self.rig)
        self.assertEqual(len(rows), len(self.rig.fixtures))
        row = rows[0]
        self.assertEqual(row.cue, "HOME")
        self.assertEqual(row.level, 100)
        self.assertEqual(row.hex, self.rig.gamut[row.tint].hex)

    def test_fade_ramp(self):
        ramp = fade_ramp(self.rig, "moss-12", steps=4)
        self.assertEqual(len(ramp), 4)
        self.assertEqual(ramp[-1], self.rig.gamut["moss-12"].rgb)

    def test_fade_ramp_unknown(self):
        with self.assertRaises(UnknownTint):
            fade_ramp(self.rig, "puce-99")

    def test_balance(self):
        value = channel_balance(self.rig, "cyan")
        self.assertEqual(len(value), 3)
        self.assertIn(hottest_family(self.rig), {"amber", "cyan", "rose", "moss", "slate", "ivory"})


if __name__ == "__main__":
    unittest.main()
