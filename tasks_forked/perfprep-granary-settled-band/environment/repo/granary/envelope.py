"""Resolved grading envelopes for a blend spec."""

from dataclasses import dataclass

RESOLUTION = 512


@dataclass(frozen=True)
class Envelope:
    spans: tuple
    span_lo: float
    span_hi: float
    step: float
    grid: tuple

    def labels(self):
        return tuple(span[0] for span in self.spans)


_ENVELOPES = {}


def build_envelope(spec):
    """Resolve a spec's raw bands into disjoint, ordered spans plus a grid."""
    ordered = sorted(spec.bands, key=lambda b: (b.low, b.high, b.label))
    spans = []
    for band in ordered:
        low = band.low if band.low > spec.floor else spec.floor
        if spans and low < spans[-1][2]:
            low = spans[-1][2]
        if low >= band.high:
            continue
        spans.append((band.label, low, band.high))

    if spans:
        span_lo = spans[0][1]
        span_hi = spans[-1][2]
    else:
        span_lo = 0.0
        span_hi = 0.0

    step = (span_hi - span_lo) / RESOLUTION if span_hi > span_lo else 0.0
    grid = []
    for index in range(RESOLUTION):
        point = span_lo + step * index
        hit = None
        for label, low, high in spans:
            if low <= point < high:
                hit = label
                break
        grid.append(hit)

    return Envelope(
        spans=tuple(spans),
        span_lo=span_lo,
        span_hi=span_hi,
        step=step,
        grid=tuple(grid),
    )


def envelope_for(spec):
    key = spec.key()
    envelope = _ENVELOPES.get(key)
    if envelope is None:
        envelope = build_envelope(spec)
        _ENVELOPES[key] = envelope
    return envelope


def forget(spec=None):
    if spec is None:
        _ENVELOPES.clear()
    else:
        _ENVELOPES.pop(spec.key(), None)


def band_of(envelope, screen_grade):
    for label, low, high in envelope.spans:
        if low <= screen_grade < high:
            return label
    return None


def lot_band(spec, lot):
    return band_of(build_envelope(spec), lot.screen_grade)
