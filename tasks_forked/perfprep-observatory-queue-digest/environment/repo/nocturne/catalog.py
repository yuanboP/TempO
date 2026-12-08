"""Descriptor text as published by the dome controller's instrument bus."""

DESCRIPTORS = {
    "gemma-4k": """
aperture 3200
settle 12
band U 3000 4000 gain 180 floor 40
band B 3800 5000 gain 210 floor 55
band V 4900 5900 gain 195 floor 50
band R 5800 7200 gain 205 floor 48
limit exposure 30 900
limit airmass 100 240
""",
    "harrow-2m": """
aperture 2000
settle 25
band B 3800 5000 gain 160 floor 60
band V 4900 5900 gain 175 floor 58
band I 7000 9000 gain 140 floor 45
limit exposure 60 1200
limit airmass 100 200
""",
    "verne-cass": """
aperture 1500
settle 40
band V 4900 5900 gain 120 floor 70
band R 5800 7200 gain 130 floor 66
limit exposure 45 600
limit airmass 100 260
""",
}


def _rows(text):
    out = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        out.append(line.split())
    return out


def _overlap(first, second):
    low = max(first[0], second[0])
    high = min(first[1], second[1])
    return high - low if high > low else 0


def compile_profile(key):
    """Turn one instrument's descriptor text into a usable profile."""
    aperture = 0
    settle = 0
    bands = {}
    limits = {}
    for row in _rows(DESCRIPTORS[key]):
        head = row[0]
        if head == "aperture":
            aperture = int(row[1])
        elif head == "settle":
            settle = int(row[1])
        elif head == "band":
            bands[row[1]] = {
                "low": int(row[2]),
                "high": int(row[3]),
                "gain": int(row[5]),
                "floor": int(row[7]),
            }
        elif head == "limit":
            limits[row[1]] = (int(row[2]), int(row[3]))
        else:
            raise ValueError("unreadable descriptor row: " + " ".join(row))

    for name, band in bands.items():
        neighbours = {}
        for other_name, other in bands.items():
            if other_name == name:
                continue
            width = _overlap((band["low"], band["high"]), (other["low"], other["high"]))
            if width:
                neighbours[other_name] = width
        band["neighbours"] = neighbours
        band["width"] = band["high"] - band["low"]
        band["throughput"] = round(band["gain"] * band["width"] / 1000)

    return {
        "key": key,
        "aperture": aperture,
        "settle": settle,
        "bands": bands,
        "limits": limits,
    }
