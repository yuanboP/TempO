"""Sample district data used by the tests and the demo scripts."""

from .records import Block

_ROOTSTOCKS = ("M9", "M26", "MM106")


def demo_store():
    """Return the raw catalogue payloads for the demo district."""
    rows = [
        ("AMB-11", "Ambleside", 900, "B"),
        ("BRW-04", "Brackenrow", 640, "A"),
        ("CDL-19", "Candlewick", 1050, "C"),
        ("DRF-02", "Driftfell", 720, "A"),
        ("ELM-27", "Elmscourt", 860, "B"),
        ("FTH-08", "Fetherton", 550, "D"),
        ("GLN-13", "Glenmarch", 980, "C"),
        ("HRP-05", "Harpsley", 610, "A"),
        ("IVR-21", "Ivrelade", 830, "B"),
        ("JSP-16", "Jaspermoor", 770, "D"),
        ("KRN-09", "Kernhollow", 1120, "C"),
        ("LDW-30", "Loamdrew", 690, "A"),
    ]
    store = {}
    for code, name, chill, group in rows:
        store[code] = {
            "code": code,
            "name": name,
            "chill_hours": chill,
            "pollen_group": group,
        }
    return store


def demo_blocks(count):
    """Return ``count`` planted blocks for the demo district."""
    codes = sorted(demo_store())
    blocks = []
    for index in range(count):
        if index % 7 == 6:
            code = "XX-000"
        else:
            code = codes[index % len(codes)]
        blocks.append(
            Block(
                block_id="B%03d" % (index + 1),
                variety=code,
                rows=6 + (index % 5),
                rootstock=_ROOTSTOCKS[index % 3],
            )
        )
    return blocks
