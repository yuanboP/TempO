"""Exceptions raised by the patchbay package."""


class PatchbayError(Exception):
    pass


class DuplicateLabel(PatchbayError):
    """Two jacks in the same rack answer to the same label."""


class UnknownJack(PatchbayError):
    """A label that no jack in the rack answers to."""
