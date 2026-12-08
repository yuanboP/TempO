"""Trait signatures.

A species\' signature is the union of the traits it carries itself and every
trait inherited from the clades it belongs to.
"""

from . import taxonomy


def expand_lineage(clade_id):
    """Every trait a clade confers, its own and its ancestors\'."""
    if clade_id not in taxonomy.CLADES:
        raise taxonomy.UnknownClade(clade_id)
    acc = set()
    seen = set()
    pending = [clade_id]
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        parents, conferred = taxonomy.CLADES[current]
        acc.update(conferred)
        pending.extend(parents)
    return frozenset(acc)


def signature_for(species_id):
    """Signature of one species, given any accepted spelling of its id."""
    rec = taxonomy.record(taxonomy.canonical_id(species_id))
    acc = set(rec.own_traits)
    for clade in rec.clades:
        acc |= expand_lineage(clade)
    return frozenset(acc)


class SignatureTable(object):
    """Signatures for a fixed set of canonical species ids."""

    __slots__ = ("_by_id",)

    def __init__(self, by_id):
        self._by_id = dict(by_id)

    def of(self, species_id):
        try:
            return self._by_id[species_id]
        except KeyError:
            raise taxonomy.UnknownSpecies(species_id) from None

    def ids(self):
        return tuple(self._by_id)

    def carrying(self, trait):
        return tuple(sorted(k for k, v in self._by_id.items() if trait in v))

    def __contains__(self, species_id):
        return species_id in self._by_id

    def __len__(self):
        return len(self._by_id)


def signature_map(species_ids):
    """Signatures for a batch of canonical species ids.

    Ids must already be canonical; pass them through
    :func:`stocking.taxonomy.canonical_id` first.
    """
    lineage = {}
    built = {}
    for species_id in species_ids:
        rec = taxonomy.record(species_id)
        acc = set(rec.own_traits)
        for clade in rec.clades:
            conferred = lineage.get(clade)
            if conferred is None:
                conferred = lineage[clade] = expand_lineage(clade)
            acc |= conferred
        built[species_id] = frozenset(acc)
    return SignatureTable(built)
