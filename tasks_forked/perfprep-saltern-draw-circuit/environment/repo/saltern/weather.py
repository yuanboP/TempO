"""Evaporation grid walked when a cascade plan is bound."""

# Eight wind bins by eight temperature bins. Values are millimetres of
# free-water loss over a notional watch, before variety and sky factors.
WIND_TEMP_GRID = (
    (1.4, 1.6, 1.9, 2.2, 2.6, 3.0, 3.4, 3.8),
    (1.6, 1.9, 2.2, 2.6, 3.1, 3.5, 4.0, 4.4),
    (1.8, 2.1, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0),
    (2.0, 2.4, 2.8, 3.3, 3.9, 4.4, 5.0, 5.6),
    (2.2, 2.6, 3.1, 3.7, 4.3, 4.9, 5.5, 6.1),
    (2.4, 2.9, 3.4, 4.0, 4.7, 5.3, 6.0, 6.7),
    (2.6, 3.1, 3.7, 4.4, 5.1, 5.8, 6.5, 7.2),
    (2.8, 3.4, 4.0, 4.7, 5.5, 6.2, 7.0, 7.8),
)


def cell_loss(wind_factor, wind_bin, temp_bin):
    base = WIND_TEMP_GRID[wind_bin][temp_bin]
    gust = 0.85 + 0.30 * ((wind_bin + 1) / 8.0) * wind_factor
    return base * gust


def settle_evaporation(wind_factor, sky_k, variety_k):
    """Mean watch loss after walking the whole wind/temperature grid."""
    total = 0.0
    for w in range(8):
        for t in range(8):
            total += cell_loss(wind_factor, w, t)
    mean = total / 64.0
    return mean * sky_k * variety_k
