"""The vault inventory: which shelf holds which folio, and which box wants what.

The inventory is fixed paperwork; it is transcribed here from the accession
registers and does not change while the vault is open.
"""

from dataclasses import dataclass


class UnknownFolio(KeyError):
    """Raised when a reference is not in the accession register."""


@dataclass(frozen=True)
class Folio:
    ref: str
    shelf: str
    title: str
    leaves: int
    condition: str


@dataclass(frozen=True)
class Box:
    code: str
    refs: tuple


SHELVES = ("north-a", "north-b", "south-c")

_TITLES = (
    "quarry lease",
    "drainage petition",
    "parish survey",
    "harbour dues",
    "turnpike account",
    "vestry minute",
    "enclosure award",
    "tithe schedule",
    "bridge warrant",
    "market charter",
    "poor rate book",
    "coroner return",
)

_CONDITIONS = ("sound", "sound", "sound", "foxed", "sound", "brittle")


def _build_register():
    register = {}
    for shelf_no, shelf in enumerate(SHELVES):
        prefix = "".join(part[0] for part in shelf.split("-")).upper()
        for seat in range(1, 15):
            ref = "%s-%03d" % (prefix, seat)
            register[ref] = Folio(
                ref=ref,
                shelf=shelf,
                title="%s %d" % (_TITLES[(shelf_no * 5 + seat) % len(_TITLES)], 1700 + seat),
                leaves=6 + ((shelf_no + 1) * seat) % 40,
                condition=_CONDITIONS[(shelf_no + seat) % len(_CONDITIONS)],
            )
    return register


REGISTER = _build_register()


def _build_boxes():
    north_a = [ref for ref in REGISTER if ref.startswith("NA-")]
    north_b = [ref for ref in REGISTER if ref.startswith("NB-")]
    south_c = [ref for ref in REGISTER if ref.startswith("SC-")]
    transfer = []
    for seat in range(12):
        transfer.append(north_a[seat])
        transfer.append(south_c[seat])
        transfer.append(north_b[seat])
    return {
        "T-14": Box(code="T-14", refs=tuple(transfer)),
        "R-02": Box(code="R-02", refs=tuple(north_b[:4])),
        "R-03": Box(code="R-03", refs=tuple(south_c[:3] + north_a[:3])),
    }


BOXES = _build_boxes()


def folio(ref):
    """Return the register entry for `ref`."""
    try:
        return REGISTER[ref]
    except KeyError:
        raise UnknownFolio(ref) from None


def shelf_of(ref):
    """Return the shelf that holds `ref`."""
    return folio(ref).shelf


def folios_on(shelf):
    """Return every register entry seated on `shelf`, in seat order."""
    return tuple(entry for entry in REGISTER.values() if entry.shelf == shelf)


def box(code):
    """Return the box with accession code `code`."""
    try:
        return BOXES[code]
    except KeyError:
        raise UnknownFolio(code) from None
