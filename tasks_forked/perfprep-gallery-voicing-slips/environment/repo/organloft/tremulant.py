from .speech import load_for


def beat_rate(loft):
    load = load_for(loft)
    return max(4.0, 8.0 - 0.01 * load)


def depth_mm(loft):
    load = load_for(loft)
    return 2.0 + 0.05 * load
