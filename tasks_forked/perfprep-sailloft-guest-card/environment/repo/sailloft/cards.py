"""Stretch cards: a written spec becomes a lattice a loft hand can walk."""

from __future__ import annotations

from .cloth import Panel
from .marks import mark_for

FIBRES = ("flax", "cotton", "hemp", "jute")
WEAVES = ("plain", "twill", "duck", "cross")
OUNCE_TENTHS = range(0, 401)


def _base_for(bands: list, fibre: str, weave: str, ounces: float) -> int:
    best = 0
    for band in bands:
        want_fibre = band.get("fibre", "*")
        want_weave = band.get("weave", "*")
        if want_fibre not in (fibre, "*"):
            continue
        if want_weave not in (weave, "*"):
            continue
        if not (float(band["oz_lo"]) <= ounces <= float(band["oz_hi"])):
            continue
        best = max(best, int(band["base"]))
    return best


class StretchIndex:
    """Walkable lattice for one raised stretch card."""

    def __init__(self, lattice: dict, penalties: dict, cutoffs: dict, thread_bonus: dict):
        self.lattice = lattice
        self.penalties = penalties
        self.cutoffs = cutoffs
        self.thread_bonus = thread_bonus

    def score(self, panel: Panel) -> dict:
        tenth = int(round(panel.ounces * 10))
        tenth = max(0, min(400, tenth))
        base = int(self.lattice.get((panel.fibre, panel.weave, tenth), 0))
        penalty = sum(int(self.penalties.get(code, 2)) for code in panel.defects)
        bonus = 0
        if panel.warp_count >= int(self.thread_bonus.get("warp", 99)):
            bonus += 1
        if panel.weft_count >= int(self.thread_bonus.get("weft", 99)):
            bonus += 1
        raw = base - penalty + bonus
        return {
            "raw": raw,
            "mark": mark_for(raw, self.cutoffs),
            "base": base,
            "penalty": penalty,
            "bonus": bonus,
        }


def raise_card(spec: dict) -> StretchIndex:
    """Turn a written stretch-card spec into a walkable lattice."""
    bands = list(spec["bands"])
    lattice = {}
    for fibre in FIBRES:
        for weave in WEAVES:
            for tenth in OUNCE_TENTHS:
                ounces = tenth / 10.0
                lattice[(fibre, weave, tenth)] = _base_for(bands, fibre, weave, ounces)
    penalties = {row["code"]: int(row["penalty"]) for row in spec.get("defects", [])}
    cutoffs = {"prime": int(spec["cutoffs"]["prime"]), "middle": int(spec["cutoffs"]["middle"])}
    thread_bonus = {
        "warp": int(spec.get("thread_bonus", {}).get("warp", 48)),
        "weft": int(spec.get("thread_bonus", {}).get("weft", 44)),
    }
    return StretchIndex(lattice, penalties, cutoffs, thread_bonus)


def score_against_spec(spec: dict, panel: Panel) -> dict:
    """Score a panel from a raw card specification (not a desk card name)."""
    return raise_card(spec).score(panel)
