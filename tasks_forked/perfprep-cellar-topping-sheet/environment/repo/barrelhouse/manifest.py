"""The manifest: a set of cask records with a code index over them."""


class UnknownCask(KeyError):
    """Raised when a code is not present in the manifest."""


class Manifest(object):
    def __init__(self, records):
        self._records = list(records)
        self._by_code = dict((record.code, record) for record in self._records)

    def __len__(self):
        return len(self._records)

    def codes(self):
        return [record.code for record in self._records]

    def records(self):
        return list(self._records)

    def record(self, code):
        try:
            return self._by_code[code]
        except KeyError:
            raise UnknownCask(code)

    def in_rack(self, rack):
        return [record for record in self._records if record.rack == rack]


def snapshot(registry):
    """Build a manifest from what the registry's feed reports right now."""
    return Manifest(registry.feed.pull())
