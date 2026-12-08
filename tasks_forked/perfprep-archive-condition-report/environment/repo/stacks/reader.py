"""Reading exposures out of a catalogue."""

from . import spool as spool_mod


class ReelReader:
    """Reads exposures for a catalogue, holding the reels it has wound."""

    def __init__(self, catalog):
        self._catalog = catalog
        self._spools = {}

    @property
    def catalog(self):
        return self._catalog

    def spool(self, reel_id):
        wound = self._spools.get(reel_id)
        if wound is None:
            wound = spool_mod.open_spool(reel_id, self._catalog.media)
            self._spools[reel_id] = wound
        return wound

    def read_frame(self, ref):
        """The exposure accessioned under REF."""
        placement = self._catalog.locate(ref)
        return self.spool(placement.reel).frame(placement.offset)

    def wound(self):
        """The reels this reader currently has in hand."""
        return sorted(self._spools)
