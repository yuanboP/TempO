import unittest

from lockside.models import Craft
from lockside.office import Office


class OfficeTests(unittest.TestCase):
    def setUp(self):
        self.office = Office()
        self.office.record(
            Craft("n1", "Nettle", 2.0, 1.0, "PA", hailed_at=4)
        )
        self.office.record(
            Craft("n2", "Sorrel", 2.1, 1.1, "PB", hailed_at=8)
        )

    def test_list_all(self):
        rows = self.office.list_craft()
        self.assertEqual({c.id for c in rows}, {"n1", "n2"})

    def test_list_one_pound(self):
        rows = self.office.list_craft("PA")
        self.assertEqual([c.id for c in rows], ["n1"])

    def test_list_returns_copies(self):
        rows = self.office.list_craft("PA")
        rows[0].name = "mutated"
        self.assertEqual(self.office.by_id("n1").name, "Nettle")

    def test_withdraw(self):
        self.office.withdraw("n1")
        self.assertIsNone(self.office.by_id("n1"))
        self.assertEqual([c.id for c in self.office.list_craft()], ["n2"])


if __name__ == "__main__":
    unittest.main()
