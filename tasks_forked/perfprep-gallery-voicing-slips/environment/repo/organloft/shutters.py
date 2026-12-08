from .speech import load_for


def shade_angle(loft):
    load = load_for(loft)
    angle = 12.0 + 0.08 * load
    if angle > 85.0:
        return 85.0
    return angle
