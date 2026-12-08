"""Published specification fragments, verbatim as the standards body ships them.

Each line is ``channel|unit|nominal|band|revision``.  A model accumulates
fragments over time; later revisions restate a channel with corrected numbers
and the restatement wins.
"""

from .errors import UnknownModel

_PUBLISHED = {
    "MX-14": (
        "torque|Nm|12.500|0.400|1",
        "runout|um|3.000|0.250|1",
        "backlash|arcmin|1.200|0.150|1",
        "preload|N|880.000|25.000|1",
        "flatness|um|0.900|0.080|1",
        "torque|Nm|12.480|0.320|3",
        "runout|um|3.050|0.200|2",
        "flatness|um|0.880|0.060|4",
    ),
    "MX-22": (
        "torque|Nm|30.000|0.900|1",
        "runout|um|2.100|0.180|1",
        "backlash|arcmin|0.800|0.090|1",
        "preload|N|1450.000|40.000|2",
        "backlash|arcmin|0.780|0.070|5",
    ),
    "QT-9": (
        "torque|Nm|4.250|0.110|1",
        "flatness|um|1.400|0.120|1",
        "preload|N|210.000|9.000|1",
        "preload|N|208.500|7.500|2",
    ),
}


def published_models():
    """Return the sorted model identifiers the store knows about."""
    return sorted(_PUBLISHED)


def fetch_fragments(model_id):
    """Return the parsed specification fragments published for ``model_id``.

    The store hands back plain dictionaries so callers may mutate them without
    disturbing the published text.
    """
    try:
        lines = _PUBLISHED[model_id]
    except KeyError:
        raise UnknownModel(model_id)

    fragments = []
    for line in lines:
        channel, unit, nominal, band, revision = line.split("|")
        fragments.append(
            {
                "channel": channel,
                "unit": unit,
                "nominal": float(nominal),
                "band": float(band),
                "revision": int(revision),
            }
        )
    return fragments
