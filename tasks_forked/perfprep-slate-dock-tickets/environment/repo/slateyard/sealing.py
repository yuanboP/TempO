from __future__ import annotations

import hashlib
from typing import Iterable

from slateyard.models import Slab


def digest_slab(slab: Slab) -> str:
    return hashlib.sha256(slab.payload()).hexdigest()


def walk_bargain(slabs: Iterable[Slab]) -> str:
    acc = hashlib.sha256()
    saw = False
    for slab in slabs:
        saw = True
        acc.update(bytes.fromhex(digest_slab(slab)))
    if not saw:
        acc.update(b"empty-bargain")
    return acc.hexdigest()
