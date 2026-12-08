"""House book for grower slips.

A clerk at the receiving window who only wants a bag of fields
uses `read_fields`.
"""

from oast import scan

_book = {}


def file_slip(text, house="main"):
    key = house + "\x1e" + text
    found = _book.get(key)
    if found is not None:
        return found
    sheet = scan.scan_slip(text)
    if house != "main" and sheet.get("house") == "main":
        sheet = dict(sheet)
        sheet["house"] = house
    _book[key] = sheet
    return sheet


def read_fields(text):
    """Bag of fields for a slip that has not been taken into the book."""
    sheet = scan.scan_slip(text)
    return _fields_of(sheet)


def _fields_of(sheet):
    return {
        "house": sheet["house"],
        "lot": sheet["lot"],
        "grower": sheet["grower"],
        "acre": sheet["acre"],
        "variety": sheet["variety"],
        "picked": sheet["picked"],
        "alpha": sheet["alpha"],
        "moisture_in": sheet["moisture_in"],
        "floors": list(sheet["floors"]),
        "hair": sheet["hair"],
        "cure": sheet["cure"],
        "sulphur": sheet["sulphur"],
        "draught": sheet["draught"],
        "pocket": sheet["pocket"],
        "finish_floor": sheet["finish_floor"],
        "notes": list(sheet["notes"]),
        "seal": sheet["seal"],
    }
