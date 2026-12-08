"""Field link to the district's remote terminal units.

One call to :func:`exchange` is one request frame on the radio link.
"""

from .fixtures import FIELD_LEVELS

FRAME_LIMIT = 64


class LinkError(Exception):
    """Raised when the field station rejects a request frame."""


def exchange(tags):
    """Send one request frame for *tags* and return the reported levels."""
    tags = list(tags)
    if not tags:
        raise LinkError("empty request frame")
    if len(tags) > FRAME_LIMIT:
        raise LinkError("frame carries at most %d tags" % FRAME_LIMIT)
    out = {}
    for tag in tags:
        if tag not in FIELD_LEVELS:
            raise LinkError("unknown tag %r" % (tag,))
        out[tag] = FIELD_LEVELS[tag]
    return out
