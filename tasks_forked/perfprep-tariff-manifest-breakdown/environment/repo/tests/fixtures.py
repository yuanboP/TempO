from tariffkit.cards import Band, RateCard
from tariffkit.shipments import BilledLine, Shipment

ZONE_UPLIFT = {"A": 0, "B": 120, "C": 250, "D": 410, "E": 600, "F": 875}

BANDS = (
    Band(25, 310),
    Band(100, 240),
    Band(300, 195),
    Band(900, 160),
)


def sample_card(accessorials=()):
    return RateCard("INL-2231", BANDS, dict(ZONE_UPLIFT), tuple(accessorials))


def sample_shipments():
    return [
        Shipment("MV-0001", "A", 18),
        Shipment("MV-0002", "C", 240, ("LFT",)),
        Shipment("MV-0003", "F", 875, ("HAZ", "RES")),
        Shipment("MV-0004", "B", 96, ()),
        Shipment("MV-0005", "D", 301, ("APT",)),
    ]


def sample_lines():
    return [
        BilledLine("MV-0001", "A", 18, 6100),
        BilledLine("MV-0002", "C", 240, 99999, ("LFT",)),
    ]
