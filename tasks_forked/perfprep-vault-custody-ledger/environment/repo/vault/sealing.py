"""Folding of leaf payloads into a bundle seal."""

_MASK = (1 << 61) - 1
_ROOT = 0x1F83D9ABFB41BD6B & _MASK


def braid(acc, chunk):
    """Mix a byte chunk into the running accumulator."""
    for byte in chunk:
        acc = ((acc * 1000003) ^ (byte + 0x9E37)) & _MASK
        acc = ((acc << 7) | (acc >> 54)) & _MASK
    return acc


def fold_payload(records):
    """Fold an ordered run of leaves into a single seal string."""
    acc = _ROOT
    for rec in records:
        acc = braid(acc, rec.leaf_id.encode("utf-8"))
        acc = braid(acc, rec.body)
        acc = (acc + rec.stamped_at * 2654435761) & _MASK
    return "sl-" + format(acc, "016x")


def short(seal):
    """Human-facing abbreviation of a seal string."""
    return seal[:11]
