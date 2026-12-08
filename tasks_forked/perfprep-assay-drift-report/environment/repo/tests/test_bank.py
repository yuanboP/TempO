import unittest

from assay.bank import InstrumentBank
from assay.specimens import Specimen


class BankTest(unittest.TestCase):
    def test_channel_serials_increase(self):
        bank = InstrumentBank()
        first = bank.open_channel()
        second = bank.open_channel()
        self.assertEqual(second.serial, first.serial + 1)
        self.assertEqual(bank.opened, 2)

    def test_channel_closes_after_context(self):
        bank = InstrumentBank()
        with bank.channel() as handle:
            self.assertFalse(handle.closed)
        self.assertTrue(handle.closed)
        with self.assertRaises(RuntimeError):
            handle.absorbance(Specimen("s1", "uv", 1.0, 1.0))

    def test_reads_are_counted(self):
        bank = InstrumentBank()
        specimen = Specimen("s1", "vis", 1.0, 1.0)
        with bank.channel() as handle:
            handle.absorbance(specimen)
            handle.absorbance(specimen)
            self.assertEqual(handle.reads, 2)


if __name__ == "__main__":
    unittest.main()
