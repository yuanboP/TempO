"""Helpers for assembling a cask from staves and nested pieces."""

from .pieces import Piece, Stave


def stave(mark, bilge=12, croze=2, shave=1, grain=()):
    return Stave(mark, bilge, croze, shave, grain)


def cluster(mark, staves):
    return Piece(mark, "cluster", parts=[], staves=list(staves))


def cant(mark, parts):
    return Piece(mark, "cant", parts=list(parts), staves=[])


def heading(mark, staves):
    return Piece(mark, "heading", parts=[], staves=list(staves))


def cask(mark, parts):
    return Piece(mark, "cask", parts=list(parts), staves=[])


def sample_tun():
    """A small two-cant tun used by the shop tests."""
    return cask(
        "tun",
        [
            cant(
                "windward",
                [
                    cluster("w1", [stave("wa", bilge=10, croze=1, shave=0, grain=(2,))]),
                    cluster("w2", [stave("wb", bilge=8, croze=2, shave=1, grain=(0, 1))]),
                ],
            ),
            cant(
                "lee",
                [
                    cluster("l1", [stave("lc", bilge=6, croze=1, shave=2, grain=(3, 3))]),
                ],
            ),
            heading("top", [stave("th", bilge=20, croze=0, shave=0, grain=())]),
        ],
    )
