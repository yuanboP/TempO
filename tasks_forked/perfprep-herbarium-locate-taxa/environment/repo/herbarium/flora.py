
"""Floras and the taxa they carry."""


class UnknownTaxon(KeyError):
    """Raised for a name a flora does not carry."""


class Taxon:
    """One accessioned taxon."""

    def __init__(self, name, rank, sheet, collected=None):
        self.name = name
        self.rank = rank
        self.sheet = sheet
        self.collected = collected

    def __repr__(self):
        return f"Taxon({self.name!r}, {self.rank!r})"


class Flora:
    """Taxa in accession order, indexed by name when the flora is compiled."""

    def __init__(self, taxa):
        self.accessioned = list(taxa)
        self._by_name = {}
        for taxon in self.accessioned:
            self._by_name.setdefault(taxon.name, taxon)

    def order(self):
        """The taxa, in the order they were accessioned."""
        for taxon in self.accessioned:
            yield taxon

    def named(self, name):
        """The taxon carried under a name."""
        try:
            return self._by_name[name]
        except KeyError:
            raise UnknownTaxon(name) from None

    def carries(self, name):
        return name in self._by_name

    def names(self):
        return [t.name for t in self.accessioned]

    def __len__(self):
        return len(self.accessioned)
