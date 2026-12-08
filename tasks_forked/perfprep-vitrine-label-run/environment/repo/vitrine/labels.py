
"""Wall labels."""

from .store import UnknownMaker


def maker_name(store, piece):
    """The name on a piece's label."""
    try:
        return store.maker(piece.maker_id)["name"]
    except UnknownMaker:
        return "unattributed"


def label_text(title, name, year):
    """The text of one wall label."""
    return f"{title} -- {name}" + (f", {year}" if year is not None else "")


def label_for(store, piece):
    """The wall label for one piece."""
    return label_text(piece.title, maker_name(store, piece), piece.year)
