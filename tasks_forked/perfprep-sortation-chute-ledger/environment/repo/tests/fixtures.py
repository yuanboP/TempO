"Shared fixtures for the test suite."

from sortline import Parcel, Rule, RuleChain, Consignment

CHAIN = RuleChain(
    rules=(
        Rule("N", "NORTH"),
        Rule("NW", "NWEST"),
        Rule("S", "SOUTH"),
        Rule("SE12", "SEAST"),
        Rule("E", "EAST"),
    ),
    fallback="MANUAL",
)

TAGS = ["N-11", "NW 04", "S/22", "SE12", "E.07", "NW-19"]


def wave(count):
    "count parcels cycling through TAGS in arrival order."
    parcels = []
    for i in range(count):
        tag = TAGS[i % len(TAGS)]
        parcels.append(
            Parcel(
                parcel_id="P%04d" % i,
                route_tag=tag,
                weight_g=100 + (i * 37) % 900,
                service="STD" if i % 3 else "EXP",
                oversize=(i % 17 == 0),
            )
        )
    return parcels


def consignment(count=48):
    return Consignment("W1", wave(count), CHAIN)
