"""Raise a cask: walk every piece and write its dressed run."""

from . import caliper


def walk_pieces(piece):
    """Yield ``piece`` then every descendant, parent before children."""
    yield piece
    for child in piece.parts:
        yield from walk_pieces(child)


def all_staves(piece):
    """Every stave on ``piece`` and beneath it, parent-local boards first."""
    found = list(piece.staves)
    for child in piece.parts:
        found.extend(all_staves(child))
    return found


def run_of(piece):
    """Dressed run of a piece: local staves plus every descendant."""
    total = 0
    for stave in piece.staves:
        total += caliper.caliper_stave(stave)
    for child in piece.parts:
        total += run_of(child)
    return total


def raise_cask(cask):
    """Write ``piece.run`` on the cask and every nested piece. Return the cask."""

    def assign(piece):
        local = 0
        for stave in piece.staves:
            local += caliper.caliper_stave(stave)
        below = 0
        for child in piece.parts:
            below += assign(child)
        piece.run = local + below
        return piece.run

    assign(cask)
    return cask
