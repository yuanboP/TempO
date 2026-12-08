
"""The tariff source."""


class UnknownBand(KeyError):
    """Raised for a band the tariff does not price."""


class Source:
    """Where tariff lines come from."""

    def __init__(self, lines=None):
        self.lines = list(lines or [])
        self.revision = 0
        self.reads = 0

    def publish(self, lines):
        """Replace the tariff and move the revision."""
        self.lines = list(lines)
        self.revision += 1
        return self.revision

    def stamp(self):
        """Which revision the source is on."""
        return self.revision

    def read(self):
        """Every tariff line, parsed."""
        self.reads += 1
        out = []
        for line in self.lines:
            band, _, rate = line.partition("=")
            out.append((band.strip(), float(rate)))
        return out
