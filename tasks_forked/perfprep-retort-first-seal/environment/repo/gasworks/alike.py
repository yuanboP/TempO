"""Pairwise likeness helpers for short, ad-hoc charge lists."""

from gasworks import seal


def seals_agree(left, right):
    return seal.charge_seal(left) == seal.charge_seal(right)


def listed_with(charges, charge, alike):
    for prior in charges:
        if alike(charge, prior):
            return True
    return False
