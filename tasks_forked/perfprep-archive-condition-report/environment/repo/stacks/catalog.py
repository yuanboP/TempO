"""The card catalogue.

The catalogue knows where every accessioned exposure sits and what the
finding aid says about it.  It knows nothing about the exposure itself --
density, emulsion and condition all live on the media and have to be read.
"""

from dataclasses import dataclass


class CatalogError(KeyError):
    """Raised when a reference is not accessioned in this catalogue."""


@dataclass(frozen=True)
class Placement:
    """Where an accessioned reference physically sits."""

    reel: str
    offset: int


@dataclass(frozen=True)
class Record:
    """One line of the finding aid."""

    ref: str
    reel: str
    offset: int
    collection: str
    accession: str

    @property
    def placement(self):
        return Placement(self.reel, self.offset)


class Catalog:
    """The finding aid together with the media it points at."""

    def __init__(self, media, records=()):
        self.media = media
        self._records = {}
        for record in records:
            self.accession(record)

    def accession(self, record):
        self._records[record.ref] = record
        return self

    def record(self, ref):
        """The finding aid line for REF, or None if it is not accessioned."""
        return self._records.get(ref)

    def locate(self, ref):
        record = self._records.get(ref)
        if record is None:
            raise CatalogError("reference %s is not accessioned" % (ref,))
        return record.placement

    def refs(self):
        return sorted(self._records)

    def refs_in(self, collection):
        return sorted(
            ref for ref, rec in self._records.items() if rec.collection == collection
        )

    def refs_accessioned(self, month):
        return sorted(
            ref for ref, rec in self._records.items() if rec.accession == month
        )

    def collections(self):
        return sorted({rec.collection for rec in self._records.values()})

    def __len__(self):
        return len(self._records)
