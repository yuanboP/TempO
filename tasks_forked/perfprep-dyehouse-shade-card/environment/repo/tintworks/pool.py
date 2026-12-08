"""The rack of vessels the floor draws from."""

from contextlib import contextmanager

from . import vessels


class VesselPool:
    """The dye house's rack. Jobs check a vessel out and hand it back."""

    def __init__(self, capacity_ml=vessels.DEFAULT_CAPACITY_ML):
        self.capacity_ml = capacity_ml
        self._idle = []

    @contextmanager
    def checkout(self):
        """Hold a vessel of this rack's capacity for the duration of a job."""
        if self._idle:
            vessel = self._idle.pop()
        else:
            vessel = vessels.forge_vessel(self.capacity_ml)
        vessel.reset()
        try:
            yield vessel
        finally:
            vessel.reset()
            self._idle.append(vessel)

    def idle_count(self):
        """How many vessels are back on the rack."""
        return len(self._idle)
