"""Faults raised by the dyehouse."""


class DyehouseError(Exception):
    """Base class for everything this package raises."""


class UnknownShade(DyehouseError):
    """The recipe names a shade that is not in the stock room."""


class BadRecipe(DyehouseError):
    """The recipe could not be read."""


class FibreFault(DyehouseError):
    """The skein cannot go into this bath."""


class BathRetired(DyehouseError):
    """The bath was drained and can no longer take skeins."""
