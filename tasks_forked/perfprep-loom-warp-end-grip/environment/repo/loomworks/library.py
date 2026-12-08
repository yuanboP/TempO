"""Drafts that turn up in every weaving notebook."""

from . import drafts


def plain_weave(ends=48, picks=32):
    threading = [end % 2 for end in range(ends)]
    tieup = [[0], [1]]
    treadling = [pick % 2 for pick in range(picks)]
    return drafts.build("plain weave", threading, tieup, treadling)


def twill_2_2(ends=48, picks=32):
    threading = [end % 4 for end in range(ends)]
    tieup = [[treadle, (treadle + 1) % 4] for treadle in range(4)]
    treadling = [pick % 4 for pick in range(picks)]
    return drafts.build("2/2 twill", threading, tieup, treadling)


def herringbone(ends=48, picks=32):
    point = [0, 1, 2, 3, 2, 1]
    threading = [point[end % len(point)] for end in range(ends)]
    tieup = [[treadle, (treadle + 1) % 4] for treadle in range(4)]
    treadling = [pick % 4 for pick in range(picks)]
    return drafts.build("herringbone", threading, tieup, treadling)


def satin_5(ends=50, picks=30):
    threading = [end % 5 for end in range(ends)]
    tieup = [[treadle] for treadle in range(5)]
    treadling = [(pick * 2) % 5 for pick in range(picks)]
    return drafts.build("5 shaft satin", threading, tieup, treadling)


def catalogue():
    return {
        "plain_weave": plain_weave(),
        "twill_2_2": twill_2_2(),
        "herringbone": herringbone(),
        "satin_5": satin_5(),
    }
