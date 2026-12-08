"""Bath preparation.

A bath is the liquor a swatch is actually dipped into.  Preparing one means
scoring every dyestuff in the recipe against the whole mordant table and
laying the results down in strike order.
"""

from dataclasses import dataclass

from .mordants import MORDANT_TABLE, best_mordant

DEFAULT_LIQUOR_RATIO = 20.0


@dataclass(frozen=True)
class Bath:
    """A prepared, immutable bath.  Dipping does not exhaust it."""

    recipe_key: str
    liquor_ratio: float
    strikes: tuple

    def strike(self, depth):
        """Return (strength, shade) for a swatch dipped at ``depth``."""
        strength = 0.0
        letters = []
        for dyestuff, mordant, score in self.strikes:
            strength += score * depth * (1.0 + len(dyestuff) / 100.0)
            letters.append(MORDANT_TABLE[mordant][2])
        strength = round(strength, 6)
        tail = int(abs(strength) * 10000) % 4096
        return strength, "%s-%03X" % ("".join(letters), tail)


def prepare_bath(recipe, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    """Prepare the bath for ``recipe`` at ``liquor_ratio``."""
    strikes = []
    for dyestuff in recipe.dyestuffs:
        mordant, score = best_mordant(dyestuff, liquor_ratio)
        strikes.append((dyestuff, mordant, score))
    strikes.sort(key=lambda item: (-item[2], item[0]))
    return Bath(recipe.key, liquor_ratio, tuple(strikes))
