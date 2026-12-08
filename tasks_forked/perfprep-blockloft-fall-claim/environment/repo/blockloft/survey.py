"""Yard surveyor: try a scrap of fall against a hung purchase."""

from __future__ import annotations


def inspect_strop(purchase, scrap):
    binds = purchase.reeve.match(scrap)
    if binds is None:
        return None
    return dict(binds)
