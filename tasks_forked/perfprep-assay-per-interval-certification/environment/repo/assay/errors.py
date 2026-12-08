"""Exceptions raised by the assay package."""


class AssayError(Exception):
    """Base class for assay errors."""


class UnknownDeposit(AssayError):
    """Raised when a deposit id is not registered with the lab."""

    def __init__(self, deposit_id):
        super().__init__("no deposit registered as %r" % (deposit_id,))
        self.deposit_id = deposit_id


class EmptyBatch(AssayError):
    """Raised when a batch carries no intervals."""
