"""Fixtures used by the loft books and the tests."""

from ropewalk.marks import Bundle, Yarn


def yarn(mark, fathoms, ply=1):
    return Yarn(mark=mark, fathoms=float(fathoms), ply=int(ply))


def strand(mark, yarns):
    return Bundle(mark=mark, parts=tuple(yarns), kind="strand")


def hawser(mark, strands):
    return Bundle(mark=mark, parts=tuple(strands), kind="hawser")


def cable(mark, hawsers):
    return Bundle(mark=mark, parts=tuple(hawsers), kind="cable")


def three_strand_hawser(mark, fathoms, ply=1):
    """A common hawser-laid piece: three strands of three yarns."""
    strands = []
    for s in range(3):
        yarns = [
            yarn("%s.s%s.y%s" % (mark, s, y), fathoms, ply) for y in range(3)
        ]
        strands.append(strand("%s.s%s" % (mark, s), yarns))
    return hawser(mark, strands)


def cable_laid(mark, fathoms, ply=1):
    """Three hawsers laid into a cable."""
    return cable(
        mark,
        [
            three_strand_hawser("%s.h%s" % (mark, i), fathoms, ply)
            for i in range(3)
        ],
    )
