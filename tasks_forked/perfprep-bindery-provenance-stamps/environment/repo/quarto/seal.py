"""Folding a gathering down to a seal."""

import hashlib

FOLD_MARKER = b"\x1e"


def fold_seal(gathering):
    """The fold seal of *gathering* as a hex string.

    The seal folds the gathering id together with the impression of every leaf,
    taken in fold order, so that a reordered or re-pulled gathering seals to a
    different value.
    """
    folder = hashlib.sha256()
    folder.update(gathering.gathering_id.encode("utf-8"))
    for impression in gathering.impressions():
        folder.update(FOLD_MARKER)
        folder.update(hashlib.sha256(impression).digest())
    return folder.hexdigest()


def short_seal(seal):
    """The twelve leading characters of a seal, as printed on a colophon."""
    return seal[:12]
