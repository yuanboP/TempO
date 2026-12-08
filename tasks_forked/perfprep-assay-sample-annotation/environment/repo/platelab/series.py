"""Reduction of raw sample series against a plate layout."""

from dataclasses import dataclass

from .wells import position_of, reagent_of


@dataclass
class Sample:
    """One reading taken from one well on one cycle."""

    code: str
    cycle: int
    value: float


def raw_pairs(layout, samples):
    """Pair every sample with the ordinal position of its well."""
    index = layout.well_index()
    return [(index[sample.code], sample.value) for sample in samples]


def baseline(layout, samples):
    """Mean value across the samples that landed in control wells."""
    index = layout.well_index()
    control_positions = {index[well.code] for well in layout.controls()}
    picked = [s.value for s in samples if index[s.code] in control_positions]
    if not picked:
        return 0.0
    return sum(picked) / len(picked)


def corrected(layout, samples):
    """Subtract the control baseline from every sample."""
    shift = baseline(layout, samples)
    index = layout.well_index()
    out = []
    for sample in samples:
        well = layout.wells[index[sample.code]]
        out.append((well.label, round(sample.value - shift, 6)))
    return out


def reagent_totals(layout, samples):
    """Sum sample values per reagent."""
    index = layout.well_index()
    totals = {}
    for sample in samples:
        reagent = layout.wells[index[sample.code]].reagent
        totals[reagent] = totals.get(reagent, 0.0) + sample.value
    return totals


def cycle_span(samples):
    """Lowest and highest cycle seen in ``samples``."""
    if not samples:
        return (0, 0)
    cycles = [s.cycle for s in samples]
    return (min(cycles), max(cycles))


def describe_well(layout, code):
    """One-line human description of a single well."""
    return "%s <- %s (slot %d)" % (code, reagent_of(layout, code), position_of(layout, code))
