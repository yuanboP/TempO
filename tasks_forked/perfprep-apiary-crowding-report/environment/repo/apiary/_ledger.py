"""Seed rows standing in for the registry's own storage."""

LINES = (
    "carnica-alpina",
    "bruckmoor-tor",
    "ligustica-vale",
    "mellifera-fen",
    "caucasica-ridge",
    "macedonica-weir",
)

BREEDERS = ("Halloran", "Nkemdi", "Vasquez", "Okonjo", "Brandt")


def _seed():
    rows = {}
    for index in range(1, 61):
        code = "QR-%04d" % index
        rows[code] = {
            "code": code,
            "maternal_line": LINES[index % len(LINES)],
            "hatch_year": 2018 + (index % 6),
            "breeder": BREEDERS[index % len(BREEDERS)],
        }
    return rows


LEDGER = _seed()
