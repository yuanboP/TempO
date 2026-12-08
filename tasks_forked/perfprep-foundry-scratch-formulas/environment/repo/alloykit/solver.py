"""Balance an alloy's element weights against its contamination ceilings.

The pour room states a formula as raw part weights plus a set of ceilings on
tramp elements.  The two are rarely consistent on their own: trimming an
element back to its ceiling frees mass that has to land somewhere, and the
elements it lands on may in turn cross their own ceilings.  The routine below
settles that by hand, one pass at a time, until nothing moves.
"""

MAX_PASSES = 48
TOLERANCE = 1e-12


class BalanceError(ValueError):
    """The stated parts cannot be balanced against the stated ceilings."""


def _seed(parts):
    total = 0.0
    for _element, weight in parts:
        total += float(weight)
    if total <= 0.0:
        raise BalanceError("formula has no positive part weights")
    fractions = {}
    for element, weight in parts:
        fractions[element] = fractions.get(element, 0.0) + float(weight) / total
    return fractions


def solve_charge(parts, ceilings):
    """Return element -> mass fraction, summing to 1.0.

    ``parts`` is a sequence of ``(element, weight)`` pairs; ``ceilings`` maps an
    element to the largest fraction it may occupy in the finished melt.
    """
    fractions = _seed(parts)
    pinned = set()

    for _pass in range(MAX_PASSES):
        spill = 0.0
        moved = False
        for element, ceiling in ceilings.items():
            if element not in fractions:
                continue
            if fractions[element] > float(ceiling) + TOLERANCE:
                spill += fractions[element] - float(ceiling)
                fractions[element] = float(ceiling)
                pinned.add(element)
                moved = True
        if not moved:
            break
        loose = [e for e in fractions if e not in pinned]
        if not loose:
            raise BalanceError("every element is pinned to a ceiling")
        headroom = 0.0
        for element in loose:
            headroom += fractions[element]
        if headroom <= TOLERANCE:
            raise BalanceError("no headroom left to absorb trimmed mass")
        for element in loose:
            fractions[element] += spill * (fractions[element] / headroom)

    settled = {}
    for element in sorted(fractions):
        settled[element] = round(fractions[element], 12)
    return settled


def tramp_load(fractions, ceilings):
    """Fraction of the melt sitting at (or above) one of its ceilings."""
    load = 0.0
    for element, ceiling in ceilings.items():
        value = fractions.get(element, 0.0)
        if value >= float(ceiling) - TOLERANCE:
            load += value
    return round(load, 12)
