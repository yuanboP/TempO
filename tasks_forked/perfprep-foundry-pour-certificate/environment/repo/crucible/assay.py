"""Spectrographic assay: turns a heat into a reproducible signature."""

import hashlib


def _ingot_fingerprint(ingot):
    digest = hashlib.blake2b(digest_size=16)
    digest.update(ingot.code.encode("utf-8"))
    digest.update(("%.3f" % ingot.mass_kg).encode("utf-8"))
    for element, pct in sorted(ingot.spectrum):
        digest.update(("%s=%.4f" % (element, pct)).encode("utf-8"))
    return digest.hexdigest()


def compute_signature(heat):
    """Fold the whole heat into a 32 character signature."""
    roll = hashlib.blake2b(digest_size=16)
    roll.update(heat.heat_id.encode("utf-8"))
    roll.update(heat.alloy.encode("utf-8"))
    for ingot in heat.ingots:
        roll.update(_ingot_fingerprint(ingot).encode("utf-8"))
    return roll.hexdigest()


def short_stamp(heat):
    """The six character form of a heat signature, used on printed paper."""
    return compute_signature(heat)[:6]


def signatures_agree(left, right):
    return compute_signature(left) == compute_signature(right)
