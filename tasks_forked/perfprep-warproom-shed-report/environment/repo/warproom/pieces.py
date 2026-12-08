"""Pieces waiting to be dressed onto a loom."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Piece:
    piece_id: str
    loom_model: str
    threading: tuple
    treadling: tuple
    width_dents: int
    ends_per_dent: int = 2
    picks: int = 0


def parse_piece(line):
    """Read one line of the dressing list.

    ``P-104 delacroix-8 threading=1,2,3,4 treadling=1,3,2,4 dents=300 epd=2 picks=1800``
    """
    parts = line.split()
    piece_id = parts[0]
    model = parts[1]
    fields = {}
    for token in parts[2:]:
        key, _, value = token.partition("=")
        fields[key] = value
    return Piece(
        piece_id=piece_id,
        loom_model=model,
        threading=tuple(int(n) for n in fields["threading"].split(",")),
        treadling=tuple(int(n) for n in fields["treadling"].split(",")),
        width_dents=int(fields["dents"]),
        ends_per_dent=int(fields.get("epd", 2)),
        picks=int(fields.get("picks", 0)),
    )
