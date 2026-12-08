"""Paper stock trims applied while a sheet is being compiled."""

ADJUSTMENTS = {
    "book": {"width_delta": 0, "height_delta": 0, "leading_delta": 0},
    "cover": {"width_delta": -4, "height_delta": -60, "leading_delta": 1},
    "insert": {"width_delta": 2, "height_delta": -108, "leading_delta": 0},
}


def names():
    return sorted(ADJUSTMENTS)


def adjustment(stock):
    try:
        return ADJUSTMENTS[stock]
    except KeyError:
        raise ValueError("unknown stock %r" % (stock,))
