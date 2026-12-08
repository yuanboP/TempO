"""Grade envelopes: the depth lattice a measured grade is judged against."""

from .model import Deposit

LATTICE_STEPS = 96
DRIFT_TERMS = 24

METHOD_ALIASES = {
    "fa": "fire_assay",
    "fireassay": "fire_assay",
    "fire": "fire_assay",
    "icp": "icp_oes",
    "icp-oes": "icp_oes",
    "icpoes": "icp_oes",
    "pxrf": "xrf",
    "portable_xrf": "xrf",
}

METHOD_BIAS = {
    "fire_assay": 1.0,
    "icp_oes": 0.94,
    "xrf": 0.82,
}

DEFAULT_BIAS = 0.75


def canonical_method(method):
    """Fold an assay method spelling onto its registered name."""
    name = str(method).strip().lower().replace(" ", "_")
    return METHOD_ALIASES.get(name, name)


def envelope_key(deposit_id, method):
    """Lattice identity for a deposit assayed by a method."""
    return (deposit_id, canonical_method(method))


def _interpolate(stops, depth_m):
    if depth_m <= stops[0].depth_m:
        head = stops[0]
        return head.cutoff_ppm, head.tolerance_ppm
    for lower, upper in zip(stops, stops[1:]):
        if depth_m <= upper.depth_m:
            span = upper.depth_m - lower.depth_m
            ratio = 0.0 if span == 0 else (depth_m - lower.depth_m) / span
            return (
                lower.cutoff_ppm + (upper.cutoff_ppm - lower.cutoff_ppm) * ratio,
                lower.tolerance_ppm
                + (upper.tolerance_ppm - lower.tolerance_ppm) * ratio,
            )
    tail = stops[-1]
    return tail.cutoff_ppm, tail.tolerance_ppm


class Envelope:
    """A compiled depth lattice of cutoffs, tolerances and channel limits."""

    __slots__ = ("deposit_id", "method", "rows", "channels")

    def __init__(self, deposit_id, method, rows, channels):
        self.deposit_id = deposit_id
        self.method = method
        self.rows = rows
        self.channels = channels

    def __repr__(self):
        return "Envelope(%r, %r, rows=%d)" % (
            self.deposit_id,
            self.method,
            len(self.rows),
        )

    def _row(self, depth_m):
        best = self.rows[0]
        best_gap = abs(best[0] - depth_m)
        for row in self.rows:
            gap = abs(row[0] - depth_m)
            if gap < best_gap:
                best = row
                best_gap = gap
        return best

    def band(self, depth_m):
        """(cutoff, tolerance) in ppm at `depth_m`."""
        row = self._row(depth_m)
        return row[1], row[2]

    def accepts(self, depth_m, grade_ppm):
        """True when `grade_ppm` clears the band at `depth_m`."""
        cutoff, tolerance = self.band(depth_m)
        return grade_ppm >= cutoff - tolerance

    def channel_limit(self, depth_m, channel):
        """Per-channel ppm limit at `depth_m`."""
        return self._row(depth_m)[3][channel]

    def depths(self):
        return tuple(row[0] for row in self.rows)


def compile_envelope(deposit, method):
    """Expand a deposit grade curve into a lattice for one assay method."""
    if not isinstance(deposit, Deposit):
        raise TypeError("compile_envelope expects a Deposit")
    name = canonical_method(method)
    bias = METHOD_BIAS.get(name, DEFAULT_BIAS)
    stops = deposit.stops
    top = stops[0].depth_m
    bottom = stops[-1].depth_m
    rows = []
    for step in range(LATTICE_STEPS + 1):
        depth = top + (bottom - top) * step / float(LATTICE_STEPS)
        cutoff, tolerance = _interpolate(stops, depth)
        limits = {}
        for position, channel in enumerate(deposit.channels):
            drift = 0.0
            for term in range(1, DRIFT_TERMS):
                drift += (((position + 1) * term) % 7) / (term * 97.0)
            limits[channel] = round(cutoff * bias * (1.0 + drift / 100.0), 6)
        rows.append(
            (
                round(depth, 4),
                round(cutoff * bias, 6),
                round(tolerance * bias, 6),
                limits,
            )
        )
    return Envelope(deposit.deposit_id, name, tuple(rows), tuple(deposit.channels))


def envelope_of(deposit, method):
    """Grade envelope for `deposit` assayed by `method`."""
    return compile_envelope(deposit, canonical_method(method))
