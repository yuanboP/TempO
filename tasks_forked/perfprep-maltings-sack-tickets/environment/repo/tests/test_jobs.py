import unittest

from maltings import board
from maltings.jobs import rake_sheet, sack_ticket

from tests.common import sample_book


class JobTests(unittest.TestCase):
    def setUp(self):
        board.reset()

    def test_rake_sheet(self):
        rows = rake_sheet(["east", "mid", "west"], sample_book(floor_days=6))
        self.assertEqual([r["alley"] for r in rows], ["east", "mid", "west"])
        self.assertEqual(rows[0]["mark"], "HF-19")
        self.assertEqual(rows[2]["floor_days"], 6)
        self.assertEqual(rows[0]["slate_hand"], rows[1]["slate_hand"])

    def test_rake_sheet_empty(self):
        self.assertEqual(rake_sheet([], sample_book()), [])

    def test_sack_ticket_fields(self):
        book = sample_book(
            mark="NV-3",
            variety="golden promise",
            moisture=14.1,
            protein=9.2,
            wet_hours=44,
            floor_days=6,
            kiln_curve=((10, 48), (12, 70)),
        )
        slip = sack_ticket("MERCHANT/004", book)
        self.assertEqual(slip["stencil"], "MERCHANT/004")
        self.assertEqual(slip["mark"], "NV-3")
        self.assertEqual(slip["variety"], "golden promise")
        self.assertEqual(slip["moisture"], 14.1)
        self.assertEqual(slip["protein"], 9.2)
        self.assertEqual(slip["wet_hours"], 44)
        self.assertEqual(slip["floor_days"], 6)
        self.assertEqual(slip["kiln_curve"], ((10, 48), (12, 70)))
        self.assertEqual(
            slip["slate_hand"],
            board.read_slate(board.post_book(book)).hand,
        )

    def test_two_sample_sacks_match_hand(self):
        book = sample_book()
        a = sack_ticket("S1", book)
        b = sack_ticket("S2", book)
        self.assertEqual(a["slate_hand"], b["slate_hand"])
        self.assertEqual(a["stencil"], "S1")
        self.assertEqual(b["stencil"], "S2")


if __name__ == "__main__":
    unittest.main()
