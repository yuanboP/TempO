"""Errors raised while reading recipes or consulting the vault."""


class DraftError(ValueError):
    """The recipe text is not a valid draft."""


class UnknownDraftError(KeyError):
    """No draft is catalogued under the requested name."""
