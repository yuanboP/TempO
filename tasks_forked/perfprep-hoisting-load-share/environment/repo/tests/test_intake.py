import unittest

from liftplan.crates import Crate
from liftplan.intake import IntakeError, check_intake, overweight_crates

from tests.fixtures import sample_assembly


class CheckIntakeTest(unittest.TestCase):
    def test_accepts_sample(self):
        self.assertEqual(check_intake(sample_assembly()), 500.0)

    def test_rejects_repeated_stencil(self):
        root = Crate("dup", tare_kg=1.0)
        root.stow(Crate("dup", tare_kg=1.0))
        with self.assertRaises(IntakeError):
            check_intake(root)

    def test_rejects_overweight_assembly(self):
        root = Crate("heavy", tare_kg=20000.0)
        with self.assertRaises(IntakeError):
            check_intake(root)


class OverweightCratesTest(unittest.TestCase):
    def test_none_in_sample(self):
        self.assertEqual(overweight_crates(sample_assembly()), [])

    def test_flags_single_fat_crate(self):
        root = Crate("skid", tare_kg=10.0)
        root.stow(Crate("anvil", tare_kg=4000.0))
        self.assertEqual(overweight_crates(root), ["anvil"])


if __name__ == "__main__":
    unittest.main()
