"""Exceptions raised by quarto."""


class QuartoError(Exception):
    """Base class for every error this package raises."""


class UnknownGathering(QuartoError):
    """Raised when a gathering id is not present in a volume."""

    def __init__(self, gathering_id):
        super().__init__("no gathering %r in this volume" % (gathering_id,))
        self.gathering_id = gathering_id
