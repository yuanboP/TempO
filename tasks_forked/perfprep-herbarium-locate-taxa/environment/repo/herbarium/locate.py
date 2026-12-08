
"""Locating a taxon in the accession sequence."""

from .flora import UnknownTaxon


def first_named(flora, name):
    """The first taxon accessioned under a name, in accession order."""
    for taxon in flora.order():
        if taxon.name == name:
            return taxon
    raise UnknownTaxon(name)


def accessioned_before(flora, name):
    """The taxa accessioned before this one, in accession order."""
    out = []
    for taxon in flora.order():
        if taxon.name == name:
            return out
        out.append(taxon)
    raise UnknownTaxon(name)


def sheet_of(flora, name):
    """Which sheet a named taxon is mounted on."""
    return first_named(flora, name).sheet
