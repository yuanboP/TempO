from dataclasses import dataclass

from sail_loft.notation import read_sketch


@dataclass(frozen=True)
class PanelLayout:
    area: float
    gores: int
    cloth: float
    seams: float
    luff: float
    leech: float
    foot: float


def cut_panels(source, rules):
    spec = read_sketch(source)
    span = spec.gores
    area = 0.0
    cloth = 0.0
    seams = 0.0
    gore_foot = spec.foot / span
    for index in range(span):
        if span == 1:
            mix = 0.5
        else:
            mix = index / (span - 1)
        hoist = spec.luff * (1.0 - mix) + spec.leech * mix
        next_mix = 1.0 if span == 1 else min(1.0, (index + 1) / (span - 1))
        next_hoist = spec.luff * (1.0 - next_mix) + spec.leech * next_mix
        area += 0.5 * gore_foot * (hoist + next_hoist)
        piece_w = gore_foot + 2.0 * rules.seam_allowance
        piece_h = hoist + 2.0 * rules.tabling
        widths = max(1, int((piece_w + rules.cloth_width - 1e-12) / rules.cloth_width))
        cloth += widths * piece_h
        if index > 0:
            seams += hoist
    return PanelLayout(
        area=area,
        gores=span,
        cloth=cloth,
        seams=seams,
        luff=spec.luff,
        leech=spec.leech,
        foot=spec.foot,
    )
