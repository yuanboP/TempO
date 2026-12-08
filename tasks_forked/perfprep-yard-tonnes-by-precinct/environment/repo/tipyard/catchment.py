"""Catchment gazetteer: origin marks walk onto windrow lots."""

from tipyard.models import OriginRecord

# precinct -> lot -> accepted marks (already normalised)
ATLAS = {
    "north-ridge": {
        "W-12": ("ash meadow", "brook cut", "alder pad"),
        "W-14": ("holly rise",),
    },
    "mill-hollow": {
        "W-07": ("cinder lane", "cinder ln"),
        "W-09": ("kiln row",),
    },
    "south-fen": {
        "W-21": ("quarry end", "reed bed"),
        "W-22": ("silt walk",),
    },
    "old-wharf": {
        "W-03": ("capstan yard",),
    },
}

_ABBREV = {
    "ln": "lane",
    "rd": "road",
    "st": "street",
    "pk": "park",
}


def normalize_mark(mark):
    if mark is None:
        return ""
    text = str(mark).casefold()
    for ch in "-_/.,":
        text = text.replace(ch, " ")
    parts = [p for p in text.split() if p]
    expanded = [_ABBREV.get(p, p) for p in parts]
    return " ".join(expanded)


def resolve_origin(mark):
    key = normalize_mark(mark)
    if not key:
        return None
    for precinct, lots in ATLAS.items():
        for lot, marks in lots.items():
            if key in marks:
                return OriginRecord(mark=key, lot=lot, precinct=precinct)
            # some tickets arrive with a trailing place-word the atlas omits
            for accepted in marks:
                if key == accepted or key.startswith(accepted + " "):
                    return OriginRecord(mark=key, lot=lot, precinct=precinct)
    return None


def precinct_of(mark):
    rec = resolve_origin(mark)
    if rec is None:
        return None
    return rec.precinct


def lot_of(mark):
    rec = resolve_origin(mark)
    if rec is None:
        return None
    return rec.lot
