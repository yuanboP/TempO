"""Matrix taxonomy: descriptors in, canonical matrix keys out."""

from dataclasses import dataclass

UNCLASSIFIED = "matrix/unassigned"

MATERIAL_ALIASES = {
    "h2o": "potable",
    "potable": "drinking-water",
    "drinking-water": "water",
    "raw-water": "water",
    "sediment": "sludge",
    "sludge": "soil",
    "soil": "solid",
    "tailings": "solid",
    "plasma": "serum",
    "serum": "whole-blood",
    "whole-blood": "biofluid",
    "stack": "flue",
    "flue": "gas",
}

PREP_ALIASES = {
    "ad": "acid",
    "acid": "acid-digest",
    "sx": "solvent",
    "solvent": "solvent-extract",
    "neat": "none",
    "none": "direct",
    "as-received": "direct",
}


@dataclass(frozen=True)
class Rule:
    """One line of the matrix table. ``*`` matches anything."""

    material: str
    prep: str
    max_dilution: int
    key: str


def _canonical(token, aliases):
    """Walk the alias chain until the token settles."""
    token = token.strip().lower().replace("_", "-")
    seen = set()
    while token in aliases and token not in seen:
        seen.add(token)
        token = aliases[token]
    return token


class MatrixTaxonomy:
    """Ordered rule table mapping descriptors onto matrix keys."""

    def __init__(self, rules):
        self._rules = tuple(rules)

    @property
    def rules(self):
        return self._rules

    def resolve(self, descriptor):
        """Canonical matrix key for a single descriptor."""
        material = _canonical(descriptor.material, MATERIAL_ALIASES)
        prep = _canonical(descriptor.prep, PREP_ALIASES)
        for rule in self._rules:
            if rule.material != "*" and rule.material != material:
                continue
            if rule.prep != "*" and rule.prep != prep:
                continue
            if descriptor.dilution > rule.max_dilution:
                continue
            return rule.key
        return UNCLASSIFIED

    def resolve_many(self, descriptors):
        """Matrix keys for a run of descriptors, in the order given."""
        settled = {}
        out = []
        for descriptor in descriptors:
            key = settled.get(descriptor)
            if key is None:
                key = self.resolve(descriptor)
                settled[descriptor] = key
            out.append(key)
        return out


def default_taxonomy():
    """The table the bench ships with."""
    return MatrixTaxonomy(
        [
            Rule("water", "direct", 4, "matrix/aqueous-direct"),
            Rule("water", "acid-digest", 200, "matrix/aqueous-digest"),
            Rule("water", "solvent-extract", 50, "matrix/aqueous-extract"),
            Rule("solid", "acid-digest", 500, "matrix/solid-digest"),
            Rule("solid", "solvent-extract", 100, "matrix/solid-extract"),
            Rule("biofluid", "direct", 2, "matrix/biofluid-direct"),
            Rule("biofluid", "solvent-extract", 25, "matrix/biofluid-extract"),
            Rule("gas", "*", 10, "matrix/gas-loop"),
        ]
    )
