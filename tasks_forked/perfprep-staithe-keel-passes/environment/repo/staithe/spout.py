"""Spout layout along the river wall."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Spout:
    index: int
    berth: str
    chute: str


def assign_spouts(spout_count, berth_names):
    if spout_count < 1:
        raise ValueError("need at least one spout")
    if not berth_names:
        raise ValueError("need at least one berth")
    names = tuple(berth_names)
    assigned = []
    for i in range(spout_count):
        berth = names[i % len(names)]
        chute = "east" if i % 2 == 0 else "west"
        assigned.append(Spout(index=i, berth=berth, chute=chute))
    return tuple(assigned)


def spout_for_berth(spouts, berth):
    for spout in spouts:
        if spout.berth == berth:
            return spout
    return spouts[0]
