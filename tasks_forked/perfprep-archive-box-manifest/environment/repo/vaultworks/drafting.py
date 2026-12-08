"""Paperwork drafted for a box before it leaves the vault."""

from .workspace import fetch_folio, shared_workspace


def _entry(record):
    return {
        "ref": record["ref"],
        "shelf": record["shelf"],
        "title": record["title"],
        "leaves": record["leaves"],
        "condition": record["condition"],
    }


def describe_folio(ref):
    """Return the manifest entry for a single folio."""
    return _entry(fetch_folio(ref))


def draft_condition_report(box):
    """List the folios in `box` that a conservator should look at."""
    desk = shared_workspace()
    flagged = []
    for ref in box.refs:
        record = desk.fetch(ref)
        if record["condition"] != "sound":
            flagged.append(
                {
                    "ref": record["ref"],
                    "condition": record["condition"],
                    "note": "%s (%d leaves)" % (record["title"], record["leaves"]),
                }
            )
    return {"box": box.code, "flagged": flagged}


def draft_transfer_note(box):
    """Summarise `box` for the carrier."""
    desk = shared_workspace()
    leaves = 0
    shelves = []
    for ref in box.refs:
        record = desk.fetch(ref)
        leaves += record["leaves"]
        if record["shelf"] not in shelves:
            shelves.append(record["shelf"])
    return {
        "box": box.code,
        "folios": len(box.refs),
        "leaves": leaves,
        "shelves": tuple(shelves),
    }


def draft_seat_list(box):
    """Return the seat order the porters should pull `box` in."""
    desk = shared_workspace()
    seats = []
    for ref in box.refs:
        record = desk.fetch(ref)
        seats.append((record["shelf"], record["ref"]))
    seats.sort()
    return tuple(seats)
