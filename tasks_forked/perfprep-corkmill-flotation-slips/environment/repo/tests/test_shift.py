from tests.support import MillCase


class PressShiftTests(MillCase):
    def test_book_covers_opened_stands(self):
        self.assertEqual(set(self.shift.book), {"alentejo-4", "catalonia-2"})

    def test_table_for_returns_the_opened_page(self):
        table = self.shift.table_for("alentejo-4")
        self.assertEqual(table.grade, "flor")
        self.assertEqual(table.sink_limit, 8)

    def test_unknown_stand_is_rejected(self):
        with self.assertRaises(KeyError):
            self.shift.table_for("extremadura-1")

    def test_stand_ids_preserve_open_order(self):
        self.assertEqual(self.shift.stand_ids, ["alentejo-4", "catalonia-2"])
