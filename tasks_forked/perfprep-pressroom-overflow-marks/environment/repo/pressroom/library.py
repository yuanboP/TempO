"""The house stylesheet library."""

SOURCES = {
    "base": {
        "leading": 12,
        "blocks": {
            "body": {"width": 68, "height": 612, "indent": 4},
            "head": {"width": 68, "height": 48, "indent": 0},
            "folio": {"width": 68, "height": 24, "indent": 0, "leading": 10},
        },
    },
    "trade": {
        "extends": "base",
        "blocks": {
            "body": {"height": 648},
            "margin": {"width": 8, "height": 648, "indent": 0},
        },
    },
    "pocket": {
        "extends": "trade",
        "leading": 11,
        "blocks": {
            "body": {"width": 58, "height": 528},
            "head": {"height": 36},
        },
    },
}


def sources():
    return dict(SOURCES)


def ids():
    return sorted(SOURCES)
