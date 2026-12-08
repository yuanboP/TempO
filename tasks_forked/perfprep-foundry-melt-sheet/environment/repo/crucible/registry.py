"""Vendor feeds and the books assembled from them."""

from .grades import GradeBook, GradeEntry, render

_FEEDS = {
    "northforge": (
        ("NF-104", "Northforge Grey 104", 1204, 7.15, "iron"),
        ("NF-118", "Northforge Grey 118", 1218, 7.21, "iron"),
        ("NF-126", "Northforge Ductile 126", 1186, 7.08, "iron"),
        ("NF-140", "Northforge Ductile 140", 1231, 7.34, "iron"),
        ("NF-207", "Northforge Bronze 207", 1042, 8.72, "copper"),
        ("NF-215", "Northforge Bronze 215", 1067, 8.81, "copper"),
        ("NF-233", "Northforge Brass 233", 995, 8.44, "copper"),
        ("NF-310", "Northforge Silumin 310", 611, 2.68, "light"),
        ("NF-318", "Northforge Silumin 318", 604, 2.66, "light"),
        ("NF-402", "Northforge Tool 402", 1425, 7.79, "steel"),
        ("NF-417", "Northforge Tool 417", 1462, 7.83, "steel"),
        ("NF-455", "Northforge Manganese 455", 1398, 7.87, "steel"),
    ),
    "caldera": (
        ("CD-01", "Caldera Pearlitic 01", 1211, 7.19, "iron"),
        ("CD-05", "Caldera Pearlitic 05", 1247, 7.26, "iron"),
        ("CD-12", "Caldera Gunmetal 12", 1013, 8.63, "copper"),
        ("CD-20", "Caldera Aluminium 20", 597, 2.64, "light"),
        ("CD-31", "Caldera Chrome 31", 1481, 7.74, "steel"),
        ("CD-33", "Caldera Chrome 33", 1503, 7.71, "steel"),
    ),
}


class UnknownVendor(KeyError):
    """Raised for a vendor with no published feed."""


def vendors():
    return tuple(sorted(_FEEDS))


def fetch_grade_book(vendor):
    """Assemble the grade book published by *vendor*."""
    try:
        rows = _FEEDS[vendor]
    except KeyError:
        raise UnknownVendor(vendor) from None
    entries = []
    seen = set()
    for code, name, liquidus, density, family in rows:
        if code in seen:
            raise ValueError("duplicate code %s in %s feed" % (code, vendor))
        if liquidus <= 0 or density <= 0:
            raise ValueError("malformed row %s in %s feed" % (code, vendor))
        seen.add(code)
        entries.append(GradeEntry(code=code, name=name, liquidus_c=int(liquidus),
                                  density=float(density), family=family))
    entries.sort(key=lambda e: (e.family, e.code))
    return GradeBook(vendor=vendor, entries=entries)


def describe(vendor, code):
    """The house line for a single published grade."""
    return render(fetch_grade_book(vendor).entry(code))
