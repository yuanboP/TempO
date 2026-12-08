"""A few drafts that ship with the package."""

from .draft import Draft


def plain_weave(ends=16, picks=16):
    threading = [end % 2 for end in range(ends)]
    tieup = [(0,), (1,)]
    treadling = [pick % 2 for pick in range(picks)]
    return Draft("plain weave", 2, threading, tieup, treadling)


def twill_2_2(ends=32, picks=32):
    threading = [end % 4 for end in range(ends)]
    tieup = [(0, 1), (1, 2), (2, 3), (3, 0)]
    treadling = [pick % 4 for pick in range(picks)]
    return Draft("2/2 twill", 4, threading, tieup, treadling)


def point_twill(ends=48, picks=48):
    run = list(range(8)) + list(range(6, 0, -1))
    threading = [run[end % len(run)] for end in range(ends)]
    tieup = [tuple(sorted({t, (t + 1) % 8, (t + 4) % 8})) for t in range(8)]
    treadling = [run[pick % len(run)] for pick in range(picks)]
    return Draft("point twill", 8, threading, tieup, treadling)
