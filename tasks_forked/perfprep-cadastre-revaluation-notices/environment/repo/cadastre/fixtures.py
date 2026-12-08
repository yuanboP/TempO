"""A deterministic roll used by the tests and by the reporting examples."""

from .parcels import Parcel
from .roll import Roll
from .zones import ZoneRule, ZoneTable

STREETS = (
    "Kelp Row", "Marram Lane", "Quarry Head", "Salter Walk",
    "Tallow Street", "Weir Bank", "Cinder Way", "Hollow Rise",
)

ZONE_CODES = ("R1A", "R1B", "R2C", "C1A", "C2B", "I1A", "I2D", "A1A")


def sample_zones():
    return ZoneTable(
        [
            ZoneRule("R1", 1.00, (120000, 190000, 260000, 340000, 430000, 560000)),
            ZoneRule("R2", 0.92, (110000, 175000, 245000, 320000, 410000, 540000)),
            ZoneRule("C1", 1.35, (150000, 230000, 310000, 400000, 520000, 680000)),
            ZoneRule("C2", 1.20, (140000, 215000, 295000, 385000, 500000, 650000)),
            ZoneRule("I1", 0.78, (100000, 160000, 225000, 300000, 390000, 510000)),
            ZoneRule("I2", 0.70, (95000, 150000, 215000, 290000, 375000, 495000)),
            ZoneRule("A", 0.55, (80000, 130000, 185000, 250000, 330000, 440000)),
            ZoneRule("", 1.00, (125000, 200000, 275000, 355000, 450000, 585000)),
        ]
    )


def sample_parcels(count=60):
    parcels = []
    for n in range(count):
        street = STREETS[n % len(STREETS)]
        zone_code = ZONE_CODES[(n * 3) % len(ZONE_CODES)]
        value = 78000 + ((n * 37) % 53) * 9500 + (n % 7) * 4100
        parcels.append(
            Parcel(
                pid="P{0:04d}".format(1000 + n * 7),
                address="{0} {1}".format(2 + (n * 5) % 88, street),
                zone_code=zone_code,
                assessed_value=value,
                area_m2=180 + (n * 23) % 900,
            )
        )
    return tuple(parcels)


def sample_roll(count=60):
    return Roll(sample_parcels(count), sample_zones())
