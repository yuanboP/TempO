"""Block specs and the register of blocks the workroom knows about."""

import hashlib
import json

POINTS = ("chest", "waist", "hip", "shoulder", "sleeve", "back")


class BlockError(ValueError):
    """Raised when a spec, a size or a block id does not make sense."""


_REGISTER = {}


def normalise(spec):
    """Fill in the missing points of a spec and put it in house order."""
    if not isinstance(spec, dict):
        raise BlockError("a block spec must be a mapping")
    base = dict(spec.get("base") or {})
    steps = dict(spec.get("steps") or {})
    for point in base:
        if point not in POINTS:
            raise BlockError("unknown measurement point " + repr(point))
    for point in steps:
        if point not in POINTS:
            raise BlockError("unknown measurement point " + repr(point))
    sizes = [str(size) for size in (spec.get("sizes") or [])]
    if not sizes:
        raise BlockError("a block carries at least one size")
    if len(set(sizes)) != len(sizes):
        raise BlockError("a run repeats a size")
    anchor = str(spec.get("anchor") or sizes[0])
    if anchor not in sizes:
        raise BlockError("the anchor size is not in the run")
    return {
        "base": {point: float(base.get(point, 0.0)) for point in POINTS},
        "steps": {point: float(steps.get(point, 0.0)) for point in POINTS},
        "sizes": sizes,
        "anchor": anchor,
        "ease": float(spec.get("ease", 0.0)),
    }


def canonical_key(spec):
    """The identity a spec has by virtue of what it says."""
    body = json.dumps(normalise(spec), sort_keys=True, separators=(",", ":"))
    return "draft/" + hashlib.blake2s(body.encode("utf-8"), digest_size=8).hexdigest()


def register(block_id, spec):
    """Put a spec in the register under a chosen id."""
    _REGISTER[str(block_id)] = normalise(spec)
    return str(block_id)


def intern(spec):
    """Put a spec in the register under its own identity and hand back the id."""
    block_id = canonical_key(spec)
    if block_id not in _REGISTER:
        _REGISTER[block_id] = normalise(spec)
    return block_id


def lookup(block_id):
    """Return the normalised spec filed under an id."""
    try:
        return _REGISTER[str(block_id)]
    except KeyError:
        raise BlockError("no block registered as " + repr(block_id))


def names():
    """Every block id the register currently holds."""
    return sorted(_REGISTER)


def forget(block_id):
    """Drop a block from the register."""
    _REGISTER.pop(str(block_id), None)
