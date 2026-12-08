from __future__ import annotations

CODES = (
    "FUG",
    "GLD",
    "CSC",
    "NBR",
    "HAL",
    "CHK",
    "SAZ",
    "MAG",
    "WIL",
    "CEN",
    "EKG",
    "STY",
    "TET",
    "BRO",
    "PHO",
    "FIR",
    "ADV",
    "PRO",
)

_CODE_SET = set(CODES)

ALIASES = {
    "FUGGLE": "FUG",
    "GOLDINGS": "GLD",
    "GOLDING": "GLD",
    "CASCADE": "CSC",
    "NORTHERNBREWER": "NBR",
    "HALLERTAU": "HAL",
    "HALLERTAUER": "HAL",
    "CHINOOK": "CHK",
    "SAAZ": "SAZ",
    "MAGNUM": "MAG",
    "WILLAMETTE": "WIL",
    "CENTENNIAL": "CEN",
    "EASTKENTGOLDINGS": "EKG",
    "EASTKENTGOLDING": "EKG",
    "STYRIANGOLDING": "STY",
    "STYRIANGOLDINGS": "STY",
    "TARGET": "TET",
    "BRAMLINGCROSS": "BRO",
    "PHOENIX": "PHO",
    "FIRSTGOLD": "FIR",
    "ADMIRAL": "ADV",
    "PROGRESS": "PRO",
}


def normalize(name: str) -> str:
    key = "".join(ch for ch in name.strip().upper() if ch.isalnum())
    if key in _CODE_SET:
        return key
    return ALIASES.get(key, key)
