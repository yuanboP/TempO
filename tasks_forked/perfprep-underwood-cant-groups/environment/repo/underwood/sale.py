from dataclasses import dataclass

from underwood.marks import cant_of
from underwood.slotting import Slotting


@dataclass(frozen=True)
class Sale:
    coupes: tuple
    slotting: Slotting
    roll: object


def open_sale(coupes, roll):
    tags = [coupe.tag for coupe in coupes]
    if len(tags) != len(set(tags)):
        raise ValueError("coupe tags must be unique")
    names = [cant_of(coupe.scribe, roll) for coupe in coupes]
    return Sale(coupes=tuple(coupes), slotting=Slotting(names), roll=roll)


def tonnage_by_cant(sale):
    acc = {name: 0 for name in sale.slotting.labels}
    for coupe, code in zip(sale.coupes, sale.slotting.codes):
        acc[sale.slotting.labels[code]] += coupe.cords
    return acc


def tags_in_slot(sale, code):
    names = sale.slotting.labels
    if code < 0 or code >= len(names):
        raise IndexError(code)
    out = []
    for coupe, slot in zip(sale.coupes, sale.slotting.codes):
        if slot == code:
            out.append(coupe.tag)
    return out


def cant_for_tag(sale, tag):
    for coupe, code in zip(sale.coupes, sale.slotting.codes):
        if coupe.tag == tag:
            return sale.slotting.labels[code]
    raise KeyError(tag)


def first_tags(sale):
    seen = set()
    out = []
    for coupe, code in zip(sale.coupes, sale.slotting.codes):
        if code in seen:
            continue
        seen.add(code)
        out.append(coupe.tag)
    return out


def cant_counts(sale):
    counts = [0] * len(sale.slotting.labels)
    for code in sale.slotting.codes:
        counts[code] += 1
    return {
        sale.slotting.labels[i]: counts[i]
        for i in range(len(sale.slotting.labels))
    }
