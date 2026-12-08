"""Level arithmetic."""


def clamp_level(level):
    value = int(level)
    if value < 0:
        return 0
    if value > 100:
        return 100
    return value


def watt_draw(rated, level):
    return rated * (level / 100.0)
