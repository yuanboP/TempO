"""Errors raised by the dyehouse package."""


class DyehouseError(Exception):
    """Base class for everything this package raises."""


class UnknownRecipe(DyehouseError):
    """A recipe code does not appear in the recipe book."""

    def __init__(self, code):
        super().__init__("no recipe filed under %r" % (code,))
        self.code = code


class UnknownVat(DyehouseError):
    """A vat id does not appear on the floor."""

    def __init__(self, vat_id):
        super().__init__("no vat on the floor with id %r" % (vat_id,))
        self.vat_id = vat_id


class BathError(DyehouseError):
    """A bath was asked for something it cannot give."""
