import unittest

from lockside.cottage import Cottage
from lockside.models import Craft
from lockside.office import Office


class CottageTests(unittest.TestCase):
    def setUp(self):
        self.office = Office()
        self.office.record(
            Craft("n1", "Nettle", 2.0, 1.0, "PA", hailed_at=4)
        )
        self.office.record(
            Craft("n2", "Sorrel", 2.1, 1.1, "PB", hailed_at=8)
        )
        self.cottage = Cottage(self.office)
        self.cottage.copy_from_office()

    def test_copy_matches_office(self):
        ids = {c.id for c in self.cottage.held()}
        self.assertEqual(ids, {"n1", "n2"})

    def test_pencil_arrival_adds(self):
        self.cottage.pencil_arrival(
            Craft("n3", "Teasel", 2.0, 0.8, "PA", hailed_at=12)
        )
        self.assertEqual(
            {c.id for c in self.cottage.held()}, {"n1", "n2", "n3"}
        )
        self.assertIsNone(self.office.by_id("n3"))

    def test_pencil_lock_in_and_out(self):
        self.cottage.pencil_lock_in("n1", "K0")
        self.assertEqual(self.cottage.on_board("n1").chamber_id, "K0")
        self.cottage.pencil_lock_out("n1", "PB")
        seen = self.cottage.on_board("n1")
        self.assertIsNone(seen.chamber_id)
        self.assertEqual(seen.pound_id, "PB")

    def test_pencil_depart(self):
        self.cottage.pencil_depart("n2")
        self.assertEqual({c.id for c in self.cottage.held()}, {"n1"})
        self.assertIsNotNone(self.office.by_id("n2"))

    def test_held_returns_copies(self):
        rows = self.cottage.held()
        rows[0].pound_id = "ZZ"
        self.assertNotEqual(self.cottage.on_board(rows[0].id).pound_id, "ZZ")


if __name__ == "__main__":
    unittest.main()
