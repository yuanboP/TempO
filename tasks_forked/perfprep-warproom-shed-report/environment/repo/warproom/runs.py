"""Whole-run views over a dressing list."""

from collections import Counter

from .planning import plan_piece_in
from .session import open_session


def plan_run(pieces):
    """Return the dressing plan for every piece in the run."""
    with open_session() as session:
        return [plan_piece_in(session, piece) for piece in pieces]


def run_summary(pieces):
    """Totals for a run: pieces, warp ends, reed dents, picks."""
    with open_session() as session:
        total_ends = 0
        total_dents = 0
        total_picks = 0
        count = 0
        for piece in pieces:
            plan = plan_piece_in(session, piece)
            total_ends += plan.warp_ends
            total_dents += plan.reed_dents
            total_picks += plan.picks
            count += 1
    return {
        "pieces": count,
        "warp_ends": total_ends,
        "reed_dents": total_dents,
        "picks": total_picks,
    }


def dressing_order(pieces):
    """Piece ids ordered so the widest warps are dressed first."""
    with open_session() as session:
        plans = [plan_piece_in(session, piece) for piece in pieces]
    plans.sort(key=lambda plan: (-plan.warp_ends, plan.piece_id))
    return [plan.piece_id for plan in plans]


def loom_load(pieces):
    """How many pieces are queued against each loom model."""
    counts = Counter()
    with open_session() as session:
        for piece in pieces:
            plan = plan_piece_in(session, piece)
            counts[plan.model] += 1
    return dict(counts)
