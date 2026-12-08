"""Certification of submitted batches."""

from .envelopes import envelope_key, envelope_of
from .errors import EmptyBatch
from .model import Verdict


class Certifier:
    """Signs off batches against the lab lattices."""

    def __init__(self, lab):
        self._lab = lab

    def certify(self, batch):
        """Batch level verdict using the batch default method."""
        if not batch.intervals:
            raise EmptyBatch(batch.batch_id)
        key = envelope_key(batch.deposit_id, batch.default_method)
        envelope = self._lab.envelope(key)
        failures = [
            interval.interval_id
            for interval in batch.intervals
            if not envelope.accepts(interval.midpoint_m(), interval.grade_ppm)
        ]
        if failures:
            return Verdict(
                batch.batch_id,
                "rejected",
                "%d of %d below band" % (len(failures), len(batch.intervals)),
            )
        return Verdict(
            batch.batch_id,
            "certified",
            "%d intervals cleared" % (len(batch.intervals),),
        )

    def channel_ceilings(self, batch, channel):
        """Ceiling for `channel` at each interval midpoint, batch method."""
        key = envelope_key(batch.deposit_id, batch.default_method)
        envelope = self._lab.envelope(key)
        return [
            (interval.interval_id, envelope.channel_limit(interval.midpoint_m(), channel))
            for interval in batch.intervals
        ]

    def certify_loose(self, deposit, batch):
        """Verdict for a batch against a deposit the lab has not registered."""
        if not batch.intervals:
            raise EmptyBatch(batch.batch_id)
        envelope = envelope_of(deposit, batch.default_method)
        failures = [
            interval.interval_id
            for interval in batch.intervals
            if not envelope.accepts(interval.midpoint_m(), interval.grade_ppm)
        ]
        status = "rejected" if failures else "certified"
        return Verdict(batch.batch_id, status, "loose %s" % (envelope.method,))
