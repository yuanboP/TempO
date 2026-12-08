"""Token handling for fixture designations and patch addresses."""

import re

_ADDRESS = re.compile(r"^(\d+)\s*/\s*(\d+)$")
_NOISE = re.compile(r"[\s_\-.]+")


def normalize(designation):
    """Fold a designation into the canonical form the patch tables are keyed by."""
    return _NOISE.sub("", str(designation)).upper()


def parse_address(token):
    """Return (universe, channel) when the token is a patch address, else None."""
    match = _ADDRESS.match(str(token).strip())
    if match is None:
        return None
    return int(match.group(1)), int(match.group(2))


def describe(fixture):
    """Human-readable one-liner for a fixture."""
    return "{0} @ {1}/{2}".format(
        fixture.designation, fixture.universe, fixture.channel
    )
