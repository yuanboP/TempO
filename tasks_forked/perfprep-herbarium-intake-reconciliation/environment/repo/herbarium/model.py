"""The one record type the herbarium stores."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Sheet:
    """A single mounted herbarium sheet."""

    accession: str
    taxon: str
    traits: tuple = ()
    collector: str = ""
    locality: str = ""
    year: int = 0

    def relabelled(self, taxon):
        """Return a copy of this sheet filed under a different taxon."""
        return replace(self, taxon=taxon)

    def with_traits(self, traits):
        """Return a copy of this sheet carrying a different trait list."""
        return replace(self, traits=tuple(traits))


def sort_by_accession(sheets):
    """Sheets ordered by accession number."""
    return sorted(sheets, key=lambda sheet: sheet.accession)
