"""Pre-certification screening of incoming batches."""

from .envelopes import envelope_key
from .model import Verdict


def screen_batch(lab, batch):
    """Flag intervals that sit under the band for the batch default method."""
    key = envelope_key(batch.deposit_id, batch.default_method)
    envelope = lab.envelope(key)
    flagged = []
    for interval in batch.intervals:
        if not envelope.accepts(interval.midpoint_m(), interval.grade_ppm):
            flagged.append(interval.interval_id)
    return tuple(flagged)


def screen_depth(lab, deposit_id, method, depth_m):
    """Band at one depth, used by the sampling desk."""
    key = envelope_key(deposit_id, method)
    envelope = lab.envelope(key)
    return envelope.band(depth_m)


def rescreen(lab, batch, method):
    """Screen a batch as if every interval had been assayed by `method`."""
    key = envelope_key(batch.deposit_id, method)
    envelope = lab.envelope(key)
    rejected = [
        interval.interval_id
        for interval in batch.intervals
        if not envelope.accepts(interval.midpoint_m(), interval.grade_ppm)
    ]
    status = "rejected" if rejected else "certified"
    return Verdict(batch.batch_id, status, "rescreen %s" % (envelope.method,))
