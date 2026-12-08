import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from excise.fixtures import make_casks
from excise.gauge import dip_seal
from excise.slips import slip_for_loose_cask


class TestLooseSlips(unittest.TestCase):
    def test_loose_slip_covers_the_yard_company(self):
        yard = make_casks(4, prefix="Y")
        slip = slip_for_loose_cask(yard[1], yard)
        self.assertEqual(slip.mark, yard[1].mark)
        self.assertEqual(slip.spirit, yard[1].spirit)
        self.assertEqual(slip.litres, yard[1].litres)
        self.assertEqual(slip.dip, dip_seal(yard))

    def test_loose_slip_changes_when_the_yard_changes(self):
        yard = make_casks(3, prefix="Y")
        other = make_casks(3, prefix="Z")
        left = slip_for_loose_cask(yard[0], yard)
        right = slip_for_loose_cask(yard[0], other)
        self.assertNotEqual(left.dip, right.dip)


if __name__ == "__main__":
    unittest.main()
