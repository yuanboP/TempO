import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from excise.fixtures import make_casks, sample_bond
from excise.gauge import dip_seal
from excise.vault import seal_bond


class TestVault(unittest.TestCase):
    def test_seal_assigns_dip_from_standing_casks(self):
        casks = make_casks(5)
        bond = seal_bond("V-1", "2026-Q2", casks, officer="R. Pike")
        self.assertEqual(bond.dip, dip_seal(casks))
        self.assertEqual(bond.vault_id, "V-1")
        self.assertEqual(bond.quarter, "2026-Q2")
        self.assertEqual(bond.officer, "R. Pike")
        self.assertEqual(bond.marks(), [c.mark for c in casks])

    def test_different_companies_receive_different_dips(self):
        left = seal_bond("V-1", "2026-Q2", make_casks(4, "A"), officer="R. Pike")
        right = seal_bond("V-1", "2026-Q2", make_casks(4, "B"), officer="R. Pike")
        self.assertNotEqual(left.dip, right.dip)

    def test_sample_bond_is_sealed(self):
        bond = sample_bond()
        self.assertEqual(len(bond.casks), 6)
        self.assertEqual(len(bond.dip), 64)


if __name__ == "__main__":
    unittest.main()
