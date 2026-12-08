"""The Hawthorn Chase mark-roll, as kept by the woodward."""

from underwood.marks import MarkRoll

_STAMPS = (
    ("HAW-W3-17", "hawthorn"),
    ("HAW-W3-18", "hawthorn"),
    ("HAW-W4-02", "hawthorn"),
    ("HAW-N1-09", "hawthorn"),
    ("ALD-E2-11", "alder"),
    ("ALD-E2-14", "alder"),
    ("ALD-E3-01", "alder"),
    ("ASH-S1-04", "ashpole"),
    ("ASH-S1-08", "ashpole"),
    ("ASH-S2-22", "ashpole"),
    ("HAZ-M2-03", "hazel"),
    ("HAZ-M2-07", "hazel"),
    ("HAZ-M3-15", "hazel"),
    ("OAK-C1-01", "oakcoppice"),
    ("OAK-C1-06", "oakcoppice"),
    ("OAK-C2-19", "oakcoppice"),
    ("WIT-B1-05", "withy"),
    ("WIT-B1-12", "withy"),
    ("WIT-B2-08", "withy"),
    ("BIR-K4-02", "birch"),
    ("BIR-K4-10", "birch"),
    ("BIR-K5-03", "birch"),
    ("MAP-P1-07", "maple"),
    ("MAP-P2-04", "maple"),
    ("MAP-P2-16", "maple"),
    ("HOL-R1-01", "holly"),
    ("HOL-R1-09", "holly"),
    ("CHE-T3-02", "chestnut"),
    ("CHE-T3-11", "chestnut"),
    ("CHE-T4-06", "chestnut"),
    ("SPN-00-01", "spinney"),
    ("OSI-00-02", "osierbed"),
    ("MST-00-03", "mastwood"),
)

_ALIASES = (
    ("hawthorn/w3/17", "HAW-W3-17"),
    ("W3-HAW-17", "HAW-W3-17"),
    ("haw.w3.18", "HAW-W3-18"),
    ("alder.e2.11", "ALD-E2-11"),
    ("E2-ALD-14", "ALD-E2-14"),
    ("ashpole/s1/04", "ASH-S1-04"),
    ("S1-ASH-08", "ASH-S1-08"),
    ("hazel.m2.03", "HAZ-M2-03"),
    ("M2-HAZ-07", "HAZ-M2-07"),
    ("oak/c1/01", "OAK-C1-01"),
    ("C1-OAK-06", "OAK-C1-06"),
    ("withy.b1.05", "WIT-B1-05"),
    ("B1-WIT-12", "WIT-B1-12"),
    ("birch/k4/02", "BIR-K4-02"),
    ("K4-BIR-10", "BIR-K4-10"),
    ("maple.p1.07", "MAP-P1-07"),
    ("P2-MAP-04", "MAP-P2-04"),
    ("holly.r1.01", "HOL-R1-01"),
    ("chestnut/t3/02", "CHE-T3-02"),
    ("T3-CHE-11", "CHE-T3-11"),
    ("old-haw-17", "HAW-W3-17"),
    ("old-ash-04", "ASH-S1-04"),
    ("retired-oak-1", "OAK-C1-01"),
)

_MERGERS = (
    ("spinney", "hawthorn"),
    ("osierbed", "withy"),
    ("mastwood", "oakcoppice"),
)

_TENANTS = (
    ("CRW", "hawthorn"),
    ("PTH", "alder"),
    ("VNR", "ashpole"),
    ("KBL", "hazel"),
    ("DRM", "oakcoppice"),
    ("SFT", "withy"),
    ("HGW", "birch"),
    ("LNT", "maple"),
    ("BRK", "holly"),
    ("WLD", "chestnut"),
)


def load_roll():
    extra = []
    for cant_code, cant in (
        ("HAW", "hawthorn"),
        ("ALD", "alder"),
        ("ASH", "ashpole"),
        ("HAZ", "hazel"),
        ("OAK", "oakcoppice"),
        ("WIT", "withy"),
        ("BIR", "birch"),
        ("MAP", "maple"),
        ("HOL", "holly"),
        ("CHE", "chestnut"),
    ):
        for n in range(30, 90):
            extra.append((f"{cant_code}-X{n:02d}-{n}", cant))
    stamps = _STAMPS + tuple(extra)
    return MarkRoll(
        stamps=stamps,
        aliases=_ALIASES,
        mergers=_MERGERS,
        tenants=_TENANTS,
    )
