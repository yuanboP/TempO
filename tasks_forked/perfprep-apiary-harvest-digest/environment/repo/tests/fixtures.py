"""Shared fixtures for the apiary test-suite."""

from apiary.records import harvest, hive, treatment


def roster(n=12):
    return [
        hive("H%03d" % i, "Y%d" % (i % 3), (i * 313) % 4000, (i * 707) % 4000)
        for i in range(n)
    ]


def harvests(hives):
    out = []
    for pos, h in enumerate(hives):
        if pos % 4 == 3:
            continue
        out.append(harvest(h.hive_id, 20 + pos % 5, 2 + pos % 7))
        if pos % 3 == 0:
            out.append(harvest(h.hive_id, 26, 1 + pos % 4))
    return out


def treatments(hives):
    codes = ["OXA", "FORM", "THY"]
    return [
        treatment(h.hive_id, 18 + pos % 3, codes[pos % 3])
        for pos, h in enumerate(hives)
        if pos % 2 == 0
    ]


def harvest_for_unknown():
    """A harvest row for a hive that is not on the roster."""
    return harvest("H999", 24, 5)
