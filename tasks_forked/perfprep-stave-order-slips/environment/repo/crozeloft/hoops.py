"""Hoop inventory against housed billets."""

from .loft import each_housed


def hoop_span(loft, croze, extra):
    """Length a hoop must cover for the blank on ``croze``."""
    billet = loft.billet_for(croze)
    return billet.length_in + extra


def hoop_card(loft, extra):
    """One hoop length per hanging blank, in loft order."""
    return [billet.length_in + extra for _croze, billet in each_housed(loft)]


def pocket_hoops(loft, crozes, extra):
    """Map each given croze object to the hoop length it needs."""
    return {croze: hoop_span(loft, croze, extra) for croze in crozes}
