
"""The link to the field stations."""


class NoSuchGauge(KeyError):
    """Raised for a gauge no station reports."""


class Link:
    """The link. Every exchange is one round trip, however many requests it carries."""

    def __init__(self, series=None):
        self.series = {k: list(v) for k, v in (series or {}).items()}
        self.trips = 0

    def exchange(self, names):
        """Ask for a batch of gauges. One round trip."""
        self.trips += 1
        out = {}
        for name in names:
            if name in self.series:
                out[name] = list(self.series[name])
        return out

    def ask(self, name):
        """Ask for one gauge."""
        got = self.exchange([name])
        try:
            return got[name]
        except KeyError:
            raise NoSuchGauge(name) from None

    def reports(self, name):
        return name in self.series

    def gauges(self):
        return list(self.series)
