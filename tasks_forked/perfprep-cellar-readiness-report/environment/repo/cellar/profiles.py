"""Varietal profiles, assembled from the cellar's rule tables.

A profile is the resolved form of three layers of rules: the family a
varietal belongs to, the region it comes from, and the varietal's own
overrides.  Nothing in the tables is stored resolved, so the layers are
walked and merged every time a profile is built.
"""

from dataclasses import dataclass

FAMILY_RULES = {
    "still-red": {"min_years": 3, "peak_years": 8, "max_years": 14, "traits": ["tannin", "oak"]},
    "still-white": {"min_years": 1, "peak_years": 4, "max_years": 7, "traits": ["acid"]},
    "sparkling": {"min_years": 2, "peak_years": 6, "max_years": 11, "traits": ["mousse"]},
    "fortified": {"min_years": 5, "peak_years": 15, "max_years": 30, "traits": ["spirit"]},
}

REGION_RULES = {
    "langhe": {"family": "still-red", "shift": {"min_years": 2, "peak_years": 4, "max_years": 6}, "traits": ["tar"]},
    "loire": {"family": "still-white", "shift": {"peak_years": 2, "max_years": 4}, "traits": ["chalk"]},
    "champagne": {"family": "sparkling", "shift": {"min_years": 1, "peak_years": 3, "max_years": 5}, "traits": ["autolysis"]},
    "douro": {"family": "fortified", "shift": {"peak_years": 5, "max_years": 10}, "traits": ["raisin"]},
    "rhone": {"family": "still-red", "shift": {"peak_years": 1, "max_years": 2}, "traits": ["pepper"]},
}

VARIETAL_RULES = {
    "nebbiolo": {"region": "langhe", "shift": {"min_years": 1, "peak_years": 2, "max_years": 4}, "traits": ["rose"]},
    "barbera": {"region": "langhe", "shift": {"peak_years": -2, "max_years": -3}, "traits": []},
    "chenin": {"region": "loire", "shift": {"peak_years": 1, "max_years": 3}, "traits": ["quince"]},
    "melon": {"region": "loire", "shift": {"max_years": -1}, "traits": ["saline"]},
    "pinot-meunier": {"region": "champagne", "shift": {}, "traits": ["orchard"]},
    "touriga": {"region": "douro", "shift": {"peak_years": 3, "max_years": 8}, "traits": ["violet"]},
    "syrah": {"region": "rhone", "shift": {"min_years": 1, "peak_years": 2, "max_years": 3}, "traits": ["olive"]},
}

# Traits that a trait implies once the wine has any real age on it.
TRAIT_IMPLIES = {
    "tannin": ["grip"],
    "grip": ["structure"],
    "autolysis": ["brioche"],
    "raisin": ["sweetness"],
    "tar": ["structure"],
    "oak": ["vanilla"],
}


@dataclass(frozen=True)
class VarietalProfile:
    """The resolved cellaring rules for one varietal."""

    varietal: str
    family: str
    region: str
    min_years: int
    peak_years: int
    max_years: int
    traits: tuple


def known_varietals():
    """Every varietal the rule tables can describe, in table order."""
    return tuple(VARIETAL_RULES)


def _expand_traits(seed):
    """Close *seed* over TRAIT_IMPLIES."""
    out = []
    queue = list(seed)
    while queue:
        trait = queue.pop(0)
        if trait in out:
            continue
        out.append(trait)
        for implied in TRAIT_IMPLIES.get(trait, ()):
            if implied not in out:
                queue.append(implied)
    return tuple(sorted(out))


def load_varietal_profile(varietal):
    """Build the profile for *varietal* by resolving its rule layers."""
    try:
        varietal_rule = VARIETAL_RULES[varietal]
    except KeyError:
        raise ValueError("unknown varietal: %s" % varietal)

    region = varietal_rule["region"]
    region_rule = REGION_RULES[region]
    family = region_rule["family"]
    family_rule = FAMILY_RULES[family]

    years = {
        "min_years": family_rule["min_years"],
        "peak_years": family_rule["peak_years"],
        "max_years": family_rule["max_years"],
    }
    traits = list(family_rule["traits"])
    for layer in (region_rule, varietal_rule):
        for key, delta in layer["shift"].items():
            years[key] = years[key] + delta
        for trait in layer["traits"]:
            if trait not in traits:
                traits.append(trait)

    if not years["min_years"] <= years["peak_years"] <= years["max_years"]:
        raise ValueError("incoherent rule layers for %s" % varietal)

    return VarietalProfile(
        varietal=varietal,
        family=family,
        region=region,
        min_years=years["min_years"],
        peak_years=years["peak_years"],
        max_years=years["max_years"],
        traits=_expand_traits(traits),
    )
