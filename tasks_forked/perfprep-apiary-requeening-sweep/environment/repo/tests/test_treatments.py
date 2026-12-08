import unittest

from apiary import Hive, Journal, RegistryLink
from apiary.treatments import record_treatment_pass, record_withdrawal_check


class TreatmentsTest(unittest.TestCase):
    def setUp(self):
        self.link = RegistryLink()
        self.journal = Journal(self.link)
        self.hives = [
            Hive("H-1", "ridge"),
            Hive("H-2", "ridge", temperament="hot"),
            Hive("H-3", "ridge", temperament="hot"),
        ]

    def test_pass_covers_every_hive(self):
        treated = record_treatment_pass(
            self.journal, self.hives, "rae", "summer", "thymol"
        )
        self.assertEqual(treated, ["H-1", "H-2", "H-3"])
        self.assertEqual(len(self.link.delivered), 3)
        self.assertEqual(self.journal.kinds(), ["treat"])

    def test_withdrawal_check_picks_hot_hives(self):
        held = record_withdrawal_check(
            self.journal, self.hives, "rae", "summer", "thymol"
        )
        self.assertEqual(held, ["H-2", "H-3"])
        self.assertEqual(self.journal.entries[0]["note"], "hold thymol")


if __name__ == "__main__":
    unittest.main()
