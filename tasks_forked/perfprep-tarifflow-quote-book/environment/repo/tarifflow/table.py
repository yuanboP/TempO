
"""The parsed tariff table."""

from .source import UnknownBand


class Table:
    """Parsed rates, refreshed only when the source has moved."""

    def __init__(self, source):
        self.source = source
        self.rates = {}
        self.stamp = None
        self.refresh()

    def refresh(self):
        """Reload the rates if, and only if, the source has moved."""
        stamp = self.source.stamp()
        if stamp == self.stamp:
            return False
        self.rates = dict(self.source.read())
        self.stamp = stamp
        return True

    def rate(self, band):
        try:
            return self.rates[band]
        except KeyError:
            raise UnknownBand(band) from None

    def prices(self, band):
        return band in self.rates

    def bands(self):
        return list(self.rates)
