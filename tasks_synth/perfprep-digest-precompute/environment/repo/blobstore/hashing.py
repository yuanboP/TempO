
"""Content hashing."""

PRIME = 1000003
MASK = (1 << 61) - 1


def digest_of(data):
    """The hex digest of these bytes."""
    value = 1469598103934665603
    for byte in data:
        value = ((value ^ byte) * PRIME) & MASK
    return f"{value:016x}"


def short(digest, width=8):
    """A shortened digest, for display."""
    return digest[:width]
