"""Static stand-in for the remote terminal units of each district."""

TAGS = [
    "WB-01", "WB-02", "WB-03", "WB-04", "WB-05", "WB-06", "WB-07",
    "WB-08", "WB-09", "WB-10", "WB-11", "WB-12", "WB-13", "WB-14",
    "EB-01", "EB-02", "EB-03", "EB-04", "EB-05", "EB-06",
    "NR-01", "NR-02", "NR-03", "NR-04", "NR-05",
]

_SEED = 7919


def _reading(tag):
    h = _SEED
    for ch in tag:
        h = (h * 131 + ord(ch)) % 100003
    return round(9.0 + (h % 4000) / 1000.0, 3)


FIELD_LEVELS = dict((tag, _reading(tag)) for tag in TAGS)
