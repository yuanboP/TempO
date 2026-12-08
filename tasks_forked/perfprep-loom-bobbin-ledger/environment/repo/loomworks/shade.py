"""Shade keys: the blended colour reading of a dressed warp."""

import hashlib
from typing import Dict

from .models import Strand, Warp


def shade_key(warp: Warp) -> str:
    """The blended shade reading of ``warp``, as a hex key."""
    digest = hashlib.blake2b(digest_size=16)
    digest.update(b"sett=%d|" % warp.sett)
    for strand in warp.iter_strands():
        digest.update(b"%d=" % strand.slot)
        digest.update(strand.blend_bytes())
        digest.update(b";")
    return digest.hexdigest()


def strand_tag(warp: Warp, strand: Strand) -> str:
    """The tag a single strand is booked under on the floor."""
    return "%s/%03d" % (shade_key(warp)[:10], strand.slot)


def shade_family(key: str) -> str:
    """Coarse shade family used when grouping warps on the rack."""
    return key[:2]


class ShadeIndex:
    """Shade keys held against the warps of one dressing floor."""

    def __init__(self) -> None:
        self._keys: Dict[str, str] = {}

    def key(self, warp: Warp) -> str:
        held = self._keys.get(warp.name)
        if held is None:
            held = shade_key(warp)
            self._keys[warp.name] = held
        return held

    def forget(self, name: str) -> None:
        self._keys.pop(name, None)

    def known(self):
        return sorted(self._keys)
