"""dyehouse -- a small studio for dyeing yarn to a recipe."""

from .bench import Dyehouse
from .errors import (
    BadRecipe,
    BathRetired,
    DyehouseError,
    FibreFault,
    UnknownShade,
)
from .recipes import Recipe, canonical_key, parse
from .runs import dye_skein, rinse_lot, sample_lot, slip_for, strip_lot
from .skeins import Skein, lot
from .vats import DEFAULT_LITRES, Dyed, Vat, charge_vat

__version__ = "0.7.2"

__all__ = [
    "BadRecipe",
    "BathRetired",
    "DEFAULT_LITRES",
    "Dyed",
    "Dyehouse",
    "DyehouseError",
    "FibreFault",
    "Recipe",
    "Skein",
    "UnknownShade",
    "Vat",
    "canonical_key",
    "charge_vat",
    "dye_skein",
    "lot",
    "parse",
    "rinse_lot",
    "sample_lot",
    "slip_for",
    "strip_lot",
]
