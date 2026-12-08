"""Seals: the short hexadecimal fingerprints stamped on bindery paperwork."""

import hashlib
from typing import Dict, Tuple

from .models import Gathering

SEAL_WIDTH = 16


def blend(seal: str, token: str) -> str:
    """Derive a subordinate fingerprint from a seal and a short token."""
    h = hashlib.blake2b(digest_size=SEAL_WIDTH)
    h.update(seal.encode("ascii"))
    h.update(b"/")
    h.update(token.encode("utf-8"))
    return h.hexdigest()


def fold_gathering(gathering: Gathering) -> str:
    """Walk the gathering leaf by leaf and fold its ink into one seal."""
    h = hashlib.blake2b(digest_size=SEAL_WIDTH)
    h.update(gathering.gid.encode("utf-8"))
    for position, leaf in enumerate(gathering.leaves):
        h.update(str(position).encode("ascii"))
        h.update(leaf.slug.encode("utf-8"))
        h.update(leaf.grain.encode("ascii"))
        h.update(hashlib.blake2b(leaf.ink, digest_size=SEAL_WIDTH).digest())
    return h.hexdigest()


class SealRegistry:
    """Holds the seal of every gathering the shop has folded."""

    def __init__(self) -> None:
        self._seals: Dict[Tuple[str, int], str] = {}

    def seal(self, gathering: Gathering) -> str:
        key = (gathering.gid, gathering.revision)
        seal = self._seals.get(key)
        if seal is None:
            seal = fold_gathering(gathering)
            self._seals[key] = seal
        return seal

    def known(self) -> int:
        return len(self._seals)

    def forget(self, gathering: Gathering) -> None:
        self._seals.pop((gathering.gid, gathering.revision), None)
