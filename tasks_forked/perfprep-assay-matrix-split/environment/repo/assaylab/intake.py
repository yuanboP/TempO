"""The intake desk vets vials one at a time as they are booked in."""

from .taxonomy import UNCLASSIFIED


class IntakeRejected(Exception):
    """Raised when a vial cannot be placed on the matrix table."""


class IntakeDesk:
    """Books arriving vials against a sheet's taxonomy."""

    def __init__(self):
        self.log = []

    def accept(self, sheet, record):
        """Vet one arriving vial and note where it landed."""
        key = sheet.matrix_of(record)
        if key == UNCLASSIFIED:
            raise IntakeRejected("%s carries no known matrix" % record.sample_id)
        self.log.append((record.sample_id, key))
        return key

    def booked(self):
        return list(self.log)
