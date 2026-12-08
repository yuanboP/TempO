from .speech import load_for
from .wind import toe_ratio


def rise_inches(loft):
    load = load_for(loft)
    return 3.5 + 0.02 * load * toe_ratio(loft.name)


def reservoir_weight(loft):
    load = load_for(loft)
    return 40.0 + 1.8 * load
