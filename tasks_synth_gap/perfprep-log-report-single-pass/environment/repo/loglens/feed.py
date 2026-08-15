"""Record delivery for the nightly maintenance job."""


class Probe:
    """Receives entries one at a time and accumulates a value."""

    def see(self, entry):
        """Consume one entry."""
        raise NotImplementedError

    def result(self):
        """Return whatever this probe accumulated."""
        raise NotImplementedError


class Feed:
    """Delivers every entry from a source to each attached probe."""

    def __init__(self, probes):
        self._probes = list(probes)

    def drain(self, entries):
        """Push each entry to every probe, then collect their results."""
        for entry in entries:
            for probe in self._probes:
                probe.see(entry)
        return [probe.result() for probe in self._probes]
