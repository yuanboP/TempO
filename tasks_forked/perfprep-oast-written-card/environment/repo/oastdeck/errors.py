class UnknownCard(KeyError):
    """No folio entry exists under the given name."""


class MalformedCard(ValueError):
    """Card text could not be read as a kiln card."""
