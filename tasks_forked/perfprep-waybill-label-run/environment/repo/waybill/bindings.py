
"""Bindings supplied by a caller."""


class Binding:
    """One supplied key/value pair, as it came off the wire."""

    def __init__(self, raw_key, value):
        self.raw_key = raw_key
        self.value = value

    @property
    def key(self):
        """The normalised key: trimmed, lower-cased, with any carrier prefix dropped."""
        key = self.raw_key.strip().lower()
        for prefix in ("x-", "wb-", "meta-"):
            while key.startswith(prefix):
                key = key[len(prefix):]
        return key.replace("-", "_")

    def __repr__(self):
        return f"Binding({self.raw_key!r}, {self.value!r})"


def index(bindings):
    """The bindings as a map, first binding wins."""
    out = {}
    for binding in bindings:
        out.setdefault(binding.key, binding.value)
    return out
