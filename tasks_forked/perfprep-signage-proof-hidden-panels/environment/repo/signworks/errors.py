"""Errors raised by the signworks stencil toolkit."""


class SignworksError(Exception):
    """Base class for every error this package raises."""


class UnknownSheet(SignworksError):
    """No sheet with that name lives in the catalog."""


class UnknownPanel(SignworksError):
    """The sheet does not define a panel with that name."""


class MissingSlot(SignworksError):
    """A slot referenced by the stencil has no value in the supplied row."""


class StencilSyntaxError(SignworksError):
    """The stencil text could not be read."""
