"""Faults a yard book can raise."""


class IncompatibleLiquor(ValueError):
    """The fibre will not take this liquor."""


class UnknownFibre(ValueError):
    """The staple is not one the yard keeps recipes for."""
