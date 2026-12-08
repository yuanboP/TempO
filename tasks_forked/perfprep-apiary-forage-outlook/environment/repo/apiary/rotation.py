"""Deciding which yard a hive should stand in."""

from dataclasses import dataclass

from .bloom import bloom_map_for


@dataclass(frozen=True)
class Move:
    hive_id: str
    from_yard: str
    to_yard: str


def best_yard(bloom, yards):
    ranked = sorted(yards, key=lambda yard: (-bloom.season_total(yard), yard))
    return ranked[0] if ranked else None


def move_for_hive(bloom, hive, yards):
    target = best_yard(bloom, yards)
    if target is None or target == hive.yard:
        return None
    return Move(hive_id=hive.hive_id, from_yard=hive.yard, to_yard=target)


def plan_rotations(apiary):
    """Moves that would put every hive in the strongest yard of the season."""
    bloom = bloom_map_for(apiary)
    yards = apiary.yards()
    moves = []
    for hive in apiary.hives:
        move = move_for_hive(bloom, hive, yards)
        if move is not None:
            moves.append(move)
    return tuple(moves)
