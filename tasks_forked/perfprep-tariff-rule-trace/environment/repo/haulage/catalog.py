"""The published tariff table.

Every corridor is quoted in four weight bands.  Heavier bands are listed
first so that the first rule a shipment satisfies is the one that applies.
"""

from __future__ import annotations

from .rules import Rule

# (code prefix, selector, service, base rate per kg, example lane)
CORRIDORS = [
    ("DOM-WEST", "US-CA>US-*", "ground", 4.10, ("US-CA", "US-NV")),
    ("DOM-EAST", "US-NY>US-*", "ground", 4.35, ("US-NY", "US-MA")),
    ("DOM-CENT", "US-IL>US-*", "ground", 3.95, ("US-IL", "US-OH")),
    ("DOM-SOUTH", "US-TX>US-*", "ground", 3.80, ("US-TX", "US-LA")),
    ("XB-NORTH", "US-*>CA-*", "ground", 5.20, ("US-WA", "CA-BC")),
    ("XB-SOUTH", "US-*>MX-*", "ground", 5.65, ("US-TX", "MX-NL")),
    ("NAM-AIR", "NAM-?>NAM-?", "air", 9.40, ("US-CA", "CA-ON")),
    ("TATL-OUT", "NAM-?>EMEA-?", "air", 12.75, ("US-NY", "GB-LND")),
    ("TATL-IN", "EMEA-?>NAM-?", "air", 12.10, ("DE-BER", "US-NY")),
    ("TPAC-OUT", "NAM-?>APAC-?", "air", 14.30, ("US-CA", "JP-TYO")),
    ("TPAC-IN", "APAC-?>NAM-?", "air", 13.85, ("CN-SHA", "US-CA")),
    ("EU-INNER", "EMEA-?>EMEA-?", "ground", 6.05, ("DE-BER", "FR-PAR")),
    ("EU-ISLAND", "GB-*>EMEA-?", "ground", 7.15, ("GB-LND", "IE-DUB")),
    ("AP-INNER", "APAC-?>APAC-?", "air", 8.60, ("SG-SIN", "JP-TYO")),
    ("AP-OCEAN", "AU-*>APAC-?", "air", 10.20, ("AU-SYD", "SG-SIN")),
    ("LA-INNER", "LATAM-?>LATAM-?", "ground", 6.90, ("BR-SAO", "AR-BUE")),
    ("LA-NORTH", "LATAM-?>NAM-?", "air", 11.45, ("BR-SAO", "US-FL")),
    ("EU-LATAM", "EMEA-?>LATAM-?", "air", 13.20, ("ES-MAD", "CL-SCL")),
    ("IN-GATE", "IN-*>EMEA-?", "air", 11.90, ("IN-BOM", "GB-LND")),
    ("CATCH-ALL", "*>*", "any", 15.00, ("ZZ-AAA", "ZZ-BBB")),
]

# (band suffix, minimum billable weight, rate multiplier)
BANDS = [
    ("B4", 1000.0, 0.71),
    ("B3", 250.0, 0.80),
    ("B2", 25.0, 0.92),
    ("B1", 0.0, 1.00),
]


def load_rules():
    """Return the tariff table as an ordered list of rules."""
    rules = []
    for prefix, selector, service, base, example in CORRIDORS:
        for suffix, minimum, multiplier in BANDS:
            rules.append(
                Rule(
                    code=prefix + "-" + suffix,
                    selector=selector,
                    service=service,
                    min_weight_kg=minimum,
                    rate_per_kg=round(base * multiplier, 4),
                    example=example,
                )
            )
    return rules
