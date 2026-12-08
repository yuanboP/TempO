"""Standing liquor: what a recipe turns into once it meets a vat."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Liquor:
    """The blended standing liquor for one recipe in one vat."""

    strength: float
    salt_gpl: float
    ph: float

    def with_salt(self, salt_gpl):
        return Liquor(self.strength, salt_gpl, self.ph)


def blend_liquor(recipe, vat):
    """Blend the standing liquor for ``recipe`` in ``vat``.

    Each dyestuff is run out over the addition profile of the machine and the
    contributions summed into a single substantivity figure.
    """
    strength = 0.0
    salt = 0.0
    for index, (name, gpl) in enumerate(recipe.dyestuffs):
        band = float(len(name) % 7) + 1.0
        held = 0.0
        for step in range(1, 481):
            denominator = float(step * step) + vat.hardness_ppm + band + index
            held += (gpl * float(step)) / denominator
        held /= 480.0
        strength += held * (1.0 + recipe.fixative / (band + 2.0))
        salt += gpl * band / (vat.hardness_ppm / 40.0 + 3.0)

    strength *= 1.0 + (vat.ceiling_c - 60.0) / 400.0
    ph = 6.4 + recipe.fixative / 12.0 - vat.hardness_ppm / 5200.0
    return Liquor(round(strength, 9), round(salt, 9), round(ph, 9))
