"""Profile keys.

A sheet's profile is its taxon plus the trait vocabulary it expands to.  Two
sheets describing the same plant in different curatorial dialects share a
profile.
"""

from . import traits


def profile_key(sheet):
    """The filing key for a single sheet."""
    taxon = traits.normalise_taxon(sheet.taxon)
    tokens = sorted(set(traits.expand(sheet.traits)))
    return taxon + "::" + "|".join(tokens)


def same_profile(left, right):
    """True when two sheets file under the same profile."""
    return profile_key(left) == profile_key(right)


class KeyTable:
    """Profile keys for a batch of sheets."""

    def __init__(self, sheets=()):
        self._keys = {}
        for sheet in sheets:
            if sheet not in self._keys:
                self._keys[sheet] = profile_key(sheet)

    def __len__(self):
        return len(self._keys)

    def __contains__(self, sheet):
        return sheet in self._keys

    def key_for(self, sheet):
        """The profile key of one sheet."""
        try:
            return self._keys[sheet]
        except KeyError:
            key = self._keys[sheet] = profile_key(sheet)
            return key

    def entries(self):
        """(sheet, key) pairs in the order the sheets were handed over."""
        return list(self._keys.items())

    def distinct(self):
        """The set of profile keys present."""
        return set(self._keys.values())
