"""The block loft: hung purchases and the falls claimed against them."""

from __future__ import annotations

from blockloft.purchase import Purchase


class FallHit:
    def __init__(self, tag, recipe, binds):
        self.tag = tag
        self.recipe = recipe
        self.binds = binds

    def __repr__(self):
        return "FallHit(%r, %r, %r)" % (self.tag, self.recipe, self.binds)

    def __eq__(self, other):
        if not isinstance(other, FallHit):
            return NotImplemented
        return (
            self.tag == other.tag
            and self.recipe == other.recipe
            and self.binds == other.binds
        )


class Loft:
    def __init__(self, name):
        self.name = name
        self._hung = []

    def hang(self, purchase):
        if not isinstance(purchase, Purchase):
            raise TypeError("hang expects a Purchase")
        for existing in self._hung:
            if existing.tag == purchase.tag:
                raise ValueError("tag %r already hung" % purchase.tag)
        self._hung.append(purchase)
        return purchase

    def unhang(self, tag):
        kept = [p for p in self._hung if p.tag != tag]
        if len(kept) == len(self._hung):
            raise KeyError(tag)
        self._hung = kept

    def hung(self):
        return list(self._hung)

    def purchase(self, tag):
        for item in self._hung:
            if item.tag == tag:
                return item
        raise KeyError(tag)

    def accept(self, tag, fall):
        purchase = self.purchase(tag)
        binds = purchase.reeve.match(fall)
        if binds is None:
            return None
        return dict(binds)


def eligible_purchases(loft, fall):
    """Return FallHit values for every hung purchase that accepts fall."""
    raise NotImplementedError("eligible_purchases")
