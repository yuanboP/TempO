"""Bulk intake paths used by the ringing office."""

from .schemes import SchemeError, check_entry


class Outcome:
    """What became of a single record the office was asked to file."""

    __slots__ = ("ring", "state", "detail")

    def __init__(self, ring, state, detail):
        self.ring = ring
        self.state = state
        self.detail = detail

    def __repr__(self):
        return "Outcome(%r, %r, %r)" % (self.ring, self.state, self.detail)

    def __eq__(self, other):
        if not isinstance(other, Outcome):
            return NotImplemented
        return ((self.ring, self.state, self.detail)
                == (other.ring, other.state, other.detail))

    def __hash__(self):
        return hash((self.ring, self.state, self.detail))


class IntakeReport:
    """Summary of a bulk intake run."""

    def __init__(self, receipts, rejected):
        self.receipts = list(receipts)
        self.rejected = list(rejected)

    def __repr__(self):
        return "IntakeReport(%d lodged, %d rejected)" % (
            len(self.receipts), len(self.rejected))

    @property
    def total(self):
        return len(self.receipts) + len(self.rejected)

    def references(self):
        return [receipt["reference"] for receipt in self.receipts]


def sift(entries):
    """Split *entries* into the ones the scheme accepts and the ones it does not.

    Returns ``(accepted, rejected)`` where *rejected* holds
    ``(ring, reason)`` pairs.
    """
    accepted = []
    rejected = []
    for entry in entries:
        try:
            check_entry(entry)
        except SchemeError as exc:
            ring = entry.get("ring") if isinstance(entry, dict) else None
            rejected.append((ring, str(exc)))
        else:
            accepted.append(entry)
    return accepted, rejected


def import_season_log(station, rows):
    """Take a whole season's log sheet from the ringing hut."""
    accepted, rejected = sift(rows)
    receipts = station.record_many(accepted)
    return IntakeReport(receipts, rejected)


def merge_recovery_file(station, rows, site):
    """Take a recovery file handed over by another scheme.

    Rows in a foreign recovery file carry no site of their own, so *site*
    is stamped on to any row that is missing one.
    """
    stamped = []
    for row in rows:
        entry = dict(row) if isinstance(row, dict) else row
        if isinstance(entry, dict) and not entry.get("site"):
            entry["site"] = site
        stamped.append(entry)
    accepted, rejected = sift(stamped)
    receipts = station.record_many(accepted)
    return IntakeReport(receipts, rejected)


def adopt_ringing_course(station, rows, trainer):
    """Take the sheets a training course produced under one trainer."""
    credited = []
    for row in rows:
        entry = dict(row) if isinstance(row, dict) else row
        if isinstance(entry, dict):
            entry["handler"] = trainer
        credited.append(entry)
    accepted, rejected = sift(credited)
    receipts = station.record_many(accepted)
    return IntakeReport(receipts, rejected)
