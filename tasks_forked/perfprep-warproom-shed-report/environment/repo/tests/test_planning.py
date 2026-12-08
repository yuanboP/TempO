import unittest

from warproom.pieces import Piece, parse_piece
from warproom.planning import PlanningError, plan_piece, plan_piece_in
from warproom.session import LoomSession


PIECE = Piece(
    piece_id="P-101",
    loom_model="delacroix-8",
    threading=(1, 2, 3, 4),
    treadling=(1, 3, 2, 4),
    width_dents=300,
    ends_per_dent=2,
    picks=1800,
)


class PlanPieceTests(unittest.TestCase):
    def test_basic_plan(self):
        plan = plan_piece(PIECE)
        self.assertEqual(plan.piece_id, "P-101")
        self.assertEqual(plan.model, "delacroix-8")
        self.assertEqual(plan.shafts, (1, 2, 3, 4))
        self.assertEqual(plan.lift_groups, ("front",))
        self.assertEqual(plan.warp_ends, 600)
        self.assertEqual(plan.sheds, 4)
        self.assertEqual(plan.picks, 1800)

    def test_plan_in_session_matches(self):
        session = LoomSession()
        self.assertEqual(plan_piece_in(session, PIECE), plan_piece(PIECE))

    def test_shaft_out_of_range(self):
        piece = Piece("P-9", "vosges-4", (1, 5), (1, 2), 100)
        with self.assertRaises(PlanningError):
            plan_piece(piece)

    def test_treadle_out_of_range(self):
        piece = Piece("P-9", "vosges-4", (1, 2), (1, 9), 100)
        with self.assertRaises(PlanningError):
            plan_piece(piece)

    def test_too_wide_for_reed(self):
        piece = Piece("P-9", "vosges-4", (1, 2), (1, 2), 900)
        with self.assertRaises(PlanningError):
            plan_piece(piece)

    def test_not_enough_heddles(self):
        piece = Piece("P-9", "vosges-4", (1,), (1, 2), 400, ends_per_dent=2)
        with self.assertRaises(PlanningError):
            plan_piece(piece)

    def test_parse_piece(self):
        piece = parse_piece(
            "P-104 delacroix-8 threading=1,2,3,4 treadling=1,3 dents=300 "
            "epd=2 picks=900"
        )
        self.assertEqual(piece.piece_id, "P-104")
        self.assertEqual(piece.threading, (1, 2, 3, 4))
        self.assertEqual(piece.picks, 900)


if __name__ == "__main__":
    unittest.main()
