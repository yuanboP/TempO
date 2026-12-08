"""Heats, the ingots they fill, and the profile of a single ingot."""

from dataclasses import dataclass, field
from typing import Optional, Tuple

from .alloys import composition_for, dominant_element, trace_excess


@dataclass(frozen=True)
class Ingot:
    tag: str
    mould: str
    sample_id: str


@dataclass(frozen=True)
class Heat:
    number: str
    grade: str
    master_sample: str
    ingots: Tuple[Ingot, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class IngotProfile:
    tag: str
    mould: str
    dominant: Optional[str]
    flagged: Tuple[str, ...]


def ingot_profile(bench, ingot, limits):
    composition = composition_for(bench, ingot.sample_id)
    if composition is None:
        return None
    return IngotProfile(
        tag=ingot.tag,
        mould=ingot.mould,
        dominant=dominant_element(composition),
        flagged=tuple(trace_excess(composition, limits)),
    )


def master_profile(bench, heat, limits):
    stand_in = Ingot(tag="master", mould="-", sample_id=heat.master_sample)
    return ingot_profile(bench, stand_in, limits)


def poured_moulds(heat):
    return sorted({ingot.mould for ingot in heat.ingots})


def ingot_by_tag(heat, tag):
    for ingot in heat.ingots:
        if ingot.tag == tag:
            return ingot
    return None
