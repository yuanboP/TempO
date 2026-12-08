
"""The silo."""

from .sensing import take_reading


class UnknownBin(KeyError):
    """Raised for a bin the silo does not hold."""


class Silo:
    """Bins, with the reading taken when each was admitted."""

    def __init__(self):
        self._contents = {}
        self._readings = {}
        self._order = []

    def admit(self, bin_id, contents):
        """Admit a bin and record its reading."""
        contents = list(contents)
        self._contents[bin_id] = contents
        self._readings[bin_id] = take_reading(bin_id, contents)
        if bin_id not in self._order:
            self._order.append(bin_id)
        return bin_id

    def contents(self, bin_id):
        try:
            return list(self._contents[bin_id])
        except KeyError:
            raise UnknownBin(bin_id) from None

    def admitted_reading(self, bin_id):
        """The reading taken when the bin was admitted."""
        try:
            return self._readings[bin_id]
        except KeyError:
            raise UnknownBin(bin_id) from None

    def bins(self):
        return list(self._order)

    def __len__(self):
        return len(self._order)
