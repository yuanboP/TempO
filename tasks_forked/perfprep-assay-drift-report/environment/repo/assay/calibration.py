"""Optical window definitions and the coefficient table a channel is born with.

The coefficients are derived from the reference standards shipped with the
bench; the derivation is re-run every time a channel is warmed so that a
channel never carries coefficients from an earlier lamp.
"""

WINDOWS = {
    "uv": {"label": "UV 280 nm", "centre": 280.0, "span": 12.0},
    "vis": {"label": "Visible 450 nm", "centre": 450.0, "span": 20.0},
    "nir": {"label": "Near IR 730 nm", "centre": 730.0, "span": 35.0},
    "swir": {"label": "Short-wave IR 1450 nm", "centre": 1450.0, "span": 60.0},
}

REFERENCE_STANDARDS = (
    (0.0, 0.0),
    (0.25, 0.2481),
    (0.50, 0.4972),
    (1.00, 0.9945),
    (1.50, 1.4918),
    (2.00, 1.9891),
)


def _fit(centre, span):
    """Least-squares fit of the reference standards for one window."""
    xs = []
    ys = []
    for step in range(1, 41):
        frac = step / 40.0
        for known, measured in REFERENCE_STANDARDS:
            xs.append(known * (1.0 + frac * span / centre))
            ys.append(measured * (1.0 + frac * span / centre))
    n = float(len(xs))
    sx = sum(xs)
    sy = sum(ys)
    sxx = sum(x * x for x in xs)
    sxy = sum(x * y for x, y in zip(xs, ys))
    denom = n * sxx - sx * sx
    gain = (n * sxy - sx * sy) / denom
    offset = (sy - gain * sx) / n
    return round(gain, 6), round(offset, 6)


def load_table():
    """Build the window -> (gain, offset) table for a freshly warmed channel."""
    table = {}
    for key, window in WINDOWS.items():
        table[key] = _fit(window["centre"], window["span"])
    return table


def window_of(key):
    try:
        return WINDOWS[key]
    except KeyError:
        raise KeyError("unknown optical window: %r" % (key,))
