"""Rated weights for every body and accessory the shop stocks."""

CLAMP_KG = 0.9
SAFETY_BOND_KG = 0.4

BODIES = {
    "wash-575": 11.2,
    "spot-1200": 24.6,
    "beam-230": 15.8,
    "par-64": 4.3,
    "strip-12": 7.5,
    "profile-750": 19.1,
    "blinder-4": 9.4,
    "haze-mini": 6.0,
}

ACCESSORIES = {
    "barndoor": 1.6,
    "gel-frame": 0.35,
    "top-hat": 0.8,
    "iris": 1.1,
    "gobo-wheel": 2.2,
    "yoke-extender": 3.4,
    "safety-cable": 0.25,
    "colour-scroller": 2.9,
}


class UnknownPart(KeyError):
    """Raised when a rig references something the catalogue has never seen."""


def body_weight(model):
    try:
        return BODIES[model]
    except KeyError:
        raise UnknownPart("no body rated as %r" % (model,))


def accessory_weight(name):
    try:
        return ACCESSORIES[name]
    except KeyError:
        raise UnknownPart("no accessory rated as %r" % (name,))


def rated_load(fixture):
    """Hanging weight of one fixture in kilograms, dressed as it will fly."""
    total = body_weight(fixture.model)
    for name in fixture.accessories:
        total += accessory_weight(name)
    total += CLAMP_KG * fixture.clamps
    total += SAFETY_BOND_KG
    return round(total, 3)
