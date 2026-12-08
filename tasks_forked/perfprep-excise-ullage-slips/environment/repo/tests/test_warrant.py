import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from excise.fixtures import sample_bond
from excise.lockbook import lock_survey, same_lock
from excise.vault import seal_bond
from excise.warrant import removal_warrant


class TestWarrantAndLock(unittest.TestCase):
    def test_warrant_allows_standing_marks(self):
        bond = sample_bond()
        marks = [bond.casks[0].mark, bond.casks[1].mark]
        warrant = removal_warrant(bond, marks, consignee="Old Quay")
        self.assertEqual(warrant.dip, bond.dip)
        self.assertEqual(warrant.allowed(), marks)
        self.assertEqual(warrant.refused, [])

    def test_warrant_refuses_unknown_marks(self):
        bond = sample_bond()
        warrant = removal_warrant(
            bond, [bond.casks[0].mark, "Z-9999"], consignee="Old Quay"
        )
        self.assertEqual(warrant.allowed(), [bond.casks[0].mark])
        self.assertEqual(warrant.refused, ["Z-9999"])
        self.assertEqual(warrant.dip, bond.dip)

    def test_lock_survey_uses_bond_dip(self):
        bond = sample_bond()
        survey = lock_survey(bond)
        self.assertEqual(survey.dip, bond.dip)
        self.assertEqual(survey.count, len(bond.casks))

    def test_same_lock_compares_desk_dips(self):
        bond = sample_bond()
        twin = seal_bond(
            bond.vault_id, bond.quarter, bond.casks, officer="N. Cole"
        )
        other = seal_bond("V-9", "2026-Q1", bond.casks[:3], officer="N. Cole")
        self.assertTrue(same_lock(bond, twin))
        self.assertFalse(same_lock(bond, other))


if __name__ == "__main__":
    unittest.main()
