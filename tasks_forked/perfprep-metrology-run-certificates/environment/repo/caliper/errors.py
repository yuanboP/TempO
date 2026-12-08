"""Exceptions raised across the bench."""


class CaliperError(Exception):
    """Base class for every error the bench raises."""


class UnknownModel(CaliperError):
    """Raised when no fragments have been published for a model."""

    def __init__(self, model_id):
        super().__init__("no published fragments for model %r" % (model_id,))
        self.model_id = model_id
