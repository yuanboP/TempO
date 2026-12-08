"""Turning a piece plus its loom profile into a dressing plan."""

from dataclasses import dataclass

from .session import open_session


class PlanningError(ValueError):
    """Raised when a piece cannot be dressed onto its loom."""


@dataclass(frozen=True)
class PiecePlan:
    piece_id: str
    model: str
    shafts: tuple
    lift_groups: tuple
    warp_ends: int
    reed_dents: int
    heddles_required: int
    sheds: int
    picks: int


def _build(profile, piece):
    shafts = tuple(sorted(set(piece.threading)))
    if not shafts:
        raise PlanningError("%s has no threading" % piece.piece_id)
    if shafts[-1] > len(profile.shafts):
        raise PlanningError(
            "%s wants shaft %d, %s has %d"
            % (piece.piece_id, shafts[-1], profile.model, len(profile.shafts))
        )
    for treadle in piece.treadling:
        if treadle < 1 or treadle > profile.treadles:
            raise PlanningError(
                "%s wants treadle %d, %s has %d"
                % (piece.piece_id, treadle, profile.model, profile.treadles)
            )
    if piece.width_dents > profile.max_reed_dents:
        raise PlanningError(
            "%s is %d dents wide, %s reeds %d"
            % (piece.piece_id, piece.width_dents, profile.model,
               profile.max_reed_dents)
        )

    warp_ends = piece.width_dents * piece.ends_per_dent
    heddles = profile.heddles_on(shafts)
    if warp_ends > heddles:
        raise PlanningError(
            "%s needs %d heddles, %s carries %d on those shafts"
            % (piece.piece_id, warp_ends, profile.model, heddles)
        )

    return PiecePlan(
        piece_id=piece.piece_id,
        model=profile.model,
        shafts=shafts,
        lift_groups=profile.lift_groups(shafts),
        warp_ends=warp_ends,
        reed_dents=piece.width_dents,
        heddles_required=warp_ends,
        sheds=len(set(piece.treadling)),
        picks=piece.picks,
    )


def plan_piece_in(session, piece):
    """Plan *piece* using the profiles held by *session*."""
    profile = session.profile_for(piece.loom_model)
    return _build(profile, piece)


def plan_piece(piece):
    """Plan a single piece."""
    with open_session() as session:
        return plan_piece_in(session, piece)
