"""Reading-room helpers.

These are the calls the desk staff make when a patron asks after one thing
in particular and there is no worksheet to hang it off.
"""

from .reader import ReelReader


def transcribe(ref, catalog):
    """The exposure accessioned under REF in CATALOG."""
    return ReelReader(catalog).read_frame(ref)


def density_of(ref, catalog):
    """The measured density of REF."""
    return transcribe(ref, catalog).density


def emulsion_of(ref, catalog):
    """The emulsion REF was struck on."""
    return transcribe(ref, catalog).emulsion
