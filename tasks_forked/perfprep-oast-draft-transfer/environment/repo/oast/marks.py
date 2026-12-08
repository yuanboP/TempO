from dataclasses import dataclass


HOUSE_ALIASES = {
    "WYE COLLEGE": "Wye",
    "WYE": "Wye",
    "FUGGLE HALL": "FuggleHall",
    "FUGGLEHALL": "FuggleHall",
    "KENTISH": "Kentish",
    "KENTISH TOWN OAST": "Kentish",
    "GOLDING YARD": "GoldingYard",
    "GOLDINGYARD": "GoldingYard",
    "PILGRIM": "Pilgrim",
    "PILGRIM HOP": "Pilgrim",
}


@dataclass(frozen=True)
class GrowerMark:
    house: str
    year: int
    lot: str


def read_grower_mark(pocket):
    raw = pocket.stamp.strip()
    parts = raw.split("/")
    if len(parts) != 3:
        raise ValueError("stamp must be HOUSE/YEAR/LOT")
    house_raw, year_raw, lot_raw = parts
    key = " ".join(house_raw.upper().split())
    house = HOUSE_ALIASES.get(key, house_raw.strip())
    return GrowerMark(house=house, year=int(year_raw), lot=lot_raw.strip())
