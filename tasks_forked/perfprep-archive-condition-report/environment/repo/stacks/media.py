"""The media store: the shelf of physical reels this vault holds.

A reel arrives as a header strip plus the run of frame entries exposed onto
it.  The header carries a checksum of the run so that a reel spliced by hand
can be told apart from one that came off the copy stand intact.
"""


def strip_checksum(entries):
    """Checksum of a run of frame entries, as printed on the header strip."""
    value = 7
    for entry in entries:
        value = (
            value * 31
            + int(entry["offset"])
            + len(entry["emulsion"])
            + int(round(float(entry["density"]) * 100))
        ) % 65521
    return value


def build_reel(reel_id, entries):
    """Assemble a reel record from ENTRIES, stamping its header strip."""
    entries = [dict(entry) for entry in entries]
    return {
        "reel": reel_id,
        "header": {"checksum": strip_checksum(entries), "length": len(entries)},
        "entries": entries,
    }


class MediaStore:
    """Everything the vault physically holds, keyed by reel."""

    def __init__(self, reels=()):
        self._reels = {}
        for reel in reels:
            self.add(reel)

    def add(self, reel):
        self._reels[reel["reel"]] = reel
        return self

    def get(self, reel_id):
        return self._reels.get(reel_id)

    def reels(self):
        return sorted(self._reels)

    def __len__(self):
        return len(self._reels)
