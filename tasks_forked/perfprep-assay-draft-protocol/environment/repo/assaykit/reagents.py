"""The reagent cabinet: what the bench is allowed to dose."""


class UnknownReagent(KeyError):
    """Raised when a protocol names something the cabinet does not stock."""


#: name -> (potency, shelf life in hours, needs a rinse afterwards)
CABINET = {
    "buffer": (1.00, 720.0, False),
    "saline": (0.85, 480.0, False),
    "lysate": (1.40, 24.0, True),
    "stain": (2.10, 96.0, True),
    "quench": (0.55, 240.0, False),
    "diluent": (0.70, 720.0, False),
}


def default_table():
    """A fresh copy of the cabinet, so callers may tune potencies locally."""
    return dict(CABINET)


def resolve(table, name):
    try:
        potency, shelf, rinses = table[name]
    except KeyError:
        raise UnknownReagent("cabinet does not stock %r" % (name,))
    return {"name": name, "potency": potency, "shelf_hours": shelf, "rinses": rinses}


def stocked(table):
    return tuple(sorted(table))
