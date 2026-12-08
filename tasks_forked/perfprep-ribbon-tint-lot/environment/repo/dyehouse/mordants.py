"""Which liquors a staple will take."""

from .cloth import FIBRES
from .errors import UnknownFibre

PROTEIN = frozenset({"wool", "silk"})
CELLULOSE = frozenset({"linen", "cotton"})

# Dyestuffs that sit on the fibre only after a metal salt.
NEED_SALT = frozenset({"madder", "weld", "cochineal", "logwood"})


def accepts(liquor, fibre):
    if fibre not in FIBRES:
        raise UnknownFibre(fibre)
    if liquor.dyestuff in NEED_SALT and liquor.mordant == "none":
        return False
    if liquor.dyestuff == "indigo" and liquor.mordant not in ("none", "lime"):
        return fibre in CELLULOSE
    return True
