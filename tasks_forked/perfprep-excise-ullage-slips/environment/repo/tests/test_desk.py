import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from excise.desk import ExciseDesk
from excise.fixtures import sample_bond


class TestDesk(unittest.TestCase):
    def test_bind_reads_the_bond_dip(self):
        bond = sample_bond()
        desk = ExciseDesk.bind(bond)
        self.assertIs(desk.bond, bond)
        self.assertEqual(desk.dip, bond.dip)

    def test_stock_line_carries_desk_dip(self):
        bond = sample_bond()
        desk = ExciseDesk.bind(bond)
        line = desk.stock_line(bond.casks[0])
        self.assertEqual(line.dip, bond.dip)
        self.assertEqual(line.mark, bond.casks[0].mark)
        self.assertEqual(line.location, bond.casks[0].location())

    def test_slip_for_carries_desk_dip(self):
        bond = sample_bond()
        desk = ExciseDesk.bind(bond)
        slip = desk.slip_for(bond.casks[2])
        self.assertEqual(slip.dip, bond.dip)
        self.assertEqual(slip.mark, bond.casks[2].mark)
        self.assertEqual(slip.spirit, bond.casks[2].spirit)
        self.assertEqual(slip.litres, bond.casks[2].litres)

    def test_survey_matches_bond(self):
        bond = sample_bond()
        survey = ExciseDesk.bind(bond).survey()
        self.assertEqual(survey.dip, bond.dip)
        self.assertEqual(survey.count, 6)
        self.assertEqual(survey.officer, bond.officer)


if __name__ == "__main__":
    unittest.main()
